#!/usr/bin/env node
// CLI companion to services/lidarService.ts — query NRCan's HRDEM coverage
// API for available LiDAR tiles at a point, without opening the 3D globe.
//
// Usage:
//   npm run query -- <lat> <lng>
//   npm run query -- 55.25 -113.21        # Calling Lake, Alberta
//   npm run query -- 55.25 -113.21 --json # raw JSON output

// Layer 2 = even UTM zones, Layer 3 = odd UTM zones (same as lidarService.ts)
const TILE_LAYERS = [
  'https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/coverage_HRDEM_en/MapServer/2/query',
  'https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/coverage_HRDEM_en/MapServer/3/query',
];

const OUT_FIELDS =
  'tile_name,project_name,provider,coord_sys,year_min,year_max,ftp_dtm,ftp_dsm,ftp_dtmHS,ftp_dtmSlo,ftp_dtmAsp,SHAPE_Area';

async function queryLayer(url, lat, lng) {
  const params = new URLSearchParams({
    geometry: `${lng},${lat}`,
    geometryType: 'esriGeometryPoint',
    inSR: '4326',
    spatialRel: 'esriSpatialRelIntersects',
    outFields: OUT_FIELDS,
    returnGeometry: 'false',
    f: 'json',
  });

  const res = await fetch(`${url}?${params}`);
  if (!res.ok) {
    throw new Error(`ESRI REST API request failed (HTTP ${res.status}) for ${url}`);
  }
  const data = await res.json();
  return data.features || [];
}

function toTile(feature) {
  const a = feature.attributes || {};
  const tileName = a.tile_name || '';
  const resMatch = tileName.match(/^(\d+m)/);
  return {
    tileName,
    projectName: a.project_name || 'Unknown Project',
    provider: a.provider || 'NRCan',
    coordSystem: a.coord_sys || '',
    yearMin: a.year_min || 0,
    yearMax: a.year_max || null,
    resolution: resMatch ? resMatch[1] : 'unknown',
    dtmUrl: a.ftp_dtm || '',
    dsmUrl: a.ftp_dsm || '',
    hillshadeUrl: a.ftp_dtmHS || '',
    slopeUrl: a.ftp_dtmSlo || '',
    aspectUrl: a.ftp_dtmAsp || '',
    tileAreaSqKm: (a.SHAPE_Area || 0) / 1_000_000,
  };
}

async function findLidarFiles(lat, lng) {
  const featureLists = await Promise.all(TILE_LAYERS.map((url) => queryLayer(url, lat, lng)));
  const tiles = featureLists.flat().map(toTile);
  // Deduplicate by dtmUrl (same as lidarService.ts)
  const seen = new Set();
  return tiles.filter((t) => {
    if (seen.has(t.dtmUrl)) return false;
    seen.add(t.dtmUrl);
    return true;
  });
}

function printTiles(lat, lng, tiles) {
  console.log(`\nLiDAR coverage at ${lat}, ${lng}`);
  if (tiles.length === 0) {
    console.log('  No HRDEM tiles found at this point.');
    console.log('  Coverage in some regions is patchy — try a few nearby points.\n');
    return;
  }
  console.log(`  Found ${tiles.length} tile(s):\n`);
  for (const t of tiles) {
    const years = t.yearMax && t.yearMax !== t.yearMin ? `${t.yearMin}–${t.yearMax}` : `${t.yearMin}`;
    console.log(`  • ${t.tileName}  [${t.resolution}, ${years}]`);
    console.log(`    Project: ${t.projectName} (${t.provider}, ${t.coordSystem})`);
    console.log(`    Area:    ${t.tileAreaSqKm.toFixed(2)} km²`);
    if (t.dtmUrl) console.log(`    DTM:       ${t.dtmUrl}`);
    if (t.dsmUrl) console.log(`    DSM:       ${t.dsmUrl}`);
    if (t.hillshadeUrl) console.log(`    Hillshade: ${t.hillshadeUrl}`);
    console.log('');
  }
}

async function main() {
  const args = process.argv.slice(2);
  const json = args.includes('--json');
  const nums = args.filter((a) => !a.startsWith('--')).map(Number);
  const [lat, lng] = nums;

  if (nums.length < 2 || Number.isNaN(lat) || Number.isNaN(lng)) {
    console.error('Usage: npm run query -- <lat> <lng> [--json]');
    console.error('Example: npm run query -- 55.25 -113.21   # Calling Lake, Alberta');
    process.exit(1);
  }

  try {
    const tiles = await findLidarFiles(lat, lng);
    if (json) {
      console.log(JSON.stringify({ coordinates: { lat, lng }, found: tiles.length > 0, tiles }, null, 2));
    } else {
      printTiles(lat, lng, tiles);
    }
  } catch (err) {
    console.error(`\nFailed to query LiDAR database: ${err instanceof Error ? err.message : err}`);
    console.error(
      'If this is HTTP 403 from a proxy, the NRCan host is blocked by the current ' +
        'network policy — run this from a machine with direct internet access.\n'
    );
    process.exit(1);
  }
}

main();
