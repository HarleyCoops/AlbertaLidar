#!/usr/bin/env node
// CLI companion to services/lidarService.ts — query NRCan's HRDEM coverage
// API and STAC DataCube (CanElevation HRDEM + MRDEM) for available elevation
// data at any point, without opening the 3D globe.
//
// Usage:
//   npm run query -- <lat> <lng> [--json]
//   npm run query -- 51.28042 -115.14481        # Ghost River Crossing, AB
//   npm run query -- 53.8667 -110.7667 --json   # Fort George, AB

const TILE_LAYERS = [
  'https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/coverage_HRDEM_en/MapServer/2/query',
  'https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/coverage_HRDEM_en/MapServer/3/query',
];

const STAC_URL = 'https://datacube.services.geo.ca/stac/api/search';

const OUT_FIELDS =
  'tile_name,project_name,provider,coord_sys,year_min,year_max,ftp_dtm,ftp_dsm,ftp_dtmHS,ftp_dtmSlo,ftp_dtmAsp,SHAPE_Area';

function bordenCode(lat, lon) {
  const L = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
  const laMajor = Math.floor((lat - 42.0) / 2);
  const loMajor = Math.floor((-lon - 52.0) / 4);
  const laMinor = Math.floor((((lat - 42.0) % 2 + 2) % 2) * 60 / 10);
  const loMinor = Math.floor((((-lon - 52.0) % 4 + 4) % 4) * 60 / 10);
  if (laMajor < 0 || laMajor >= 26 || loMajor < 0 || loMajor >= 26) return 'N/A';
  return `${L[laMajor]}${L[laMinor].toLowerCase()}${L[loMajor]}${L[loMinor].toLowerCase()}`;
}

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
  if (!res.ok) throw new Error(`ESRI REST API request failed (HTTP ${res.status})`);
  const data = await res.json();
  if (data.error) throw new Error(data.error.message || 'ESRI REST error');
  return data.features || [];
}

async function queryStac(lat, lng) {
  const d = 0.01;
  const bbox = `${(lng - d).toFixed(5)},${(lat - d).toFixed(5)},${(lng + d).toFixed(5)},${(lat + d).toFixed(5)}`;
  const out = {};
  for (const col of ['hrdem-lidar', 'hrdem-mosaic-1m', 'mrdem-30']) {
    try {
      const r = await fetch(`${STAC_URL}?collections=${col}&bbox=${bbox}&limit=5`);
      if (r.ok) {
        const j = await r.json();
        out[col] = (j.features || []).map((f) => ({
          id: f.id,
          dtm: f.assets?.dtm?.href || null,
          dsm: f.assets?.dsm?.href || null,
        }));
      }
    } catch {
      out[col] = [];
    }
  }
  return out;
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

async function main() {
  const args = process.argv.slice(2);
  const asJson = args.includes('--json');
  const nums = args.filter((a) => !a.startsWith('--') || /^-\d/.test(a)).map(Number);
  const [lat, lng] = nums;

  if (nums.length < 2 || Number.isNaN(lat) || Number.isNaN(lng)) {
    console.error('Usage: npm run query -- <lat> <lng> [--json]');
    console.error('Example: npm run query -- 51.28042 -115.14481');
    process.exit(1);
  }

  const [featureLists, stac] = await Promise.all([
    Promise.all(TILE_LAYERS.map((u) => queryLayer(u, lat, lng))),
    queryStac(lat, lng),
  ]);
  const seen = new Set();
  const tiles = featureLists.flat().map(toTile).filter((t) => {
    if (seen.has(t.dtmUrl)) return false;
    seen.add(t.dtmUrl);
    return true;
  });
  const borden = bordenCode(lat, lng);

  if (asJson) {
    console.log(JSON.stringify({ coordinates: { lat, lng }, borden, found: tiles.length > 0, tiles, stac }, null, 2));
    return;
  }

  console.log(`\nAlbertaLidar coverage query — (${lat}, ${lng})  [Borden: ${borden}]`);
  console.log(`  HRDEM ESRI tiles: ${tiles.length}`);
  for (const t of tiles) {
    const years = t.yearMax && t.yearMax !== t.yearMin ? `${t.yearMin}–${t.yearMax}` : `${t.yearMin}`;
    console.log(`    • ${t.tileName} [${t.resolution}, ${years}] — ${t.projectName} (${t.provider})`);
    if (t.dtmUrl) console.log(`      DTM: ${t.dtmUrl}`);
  }
  console.log(`  NRCan STAC DataCube collections:`);
  for (const [col, items] of Object.entries(stac)) {
    console.log(`    • ${col}: ${items.length} item(s)${items[0]?.dtm ? ` -> ${items[0].dtm}` : ''}`);
  }
  console.log(`\nTip: run 'python pipeline/22_universal_explorer.py ${lat} ${lng} 500' for full COPC point-cloud + LRM rendering.\n`);
}

main().catch((err) => {
  console.error(`\nFailed to query LiDAR database: ${err instanceof Error ? err.message : err}`);
  process.exit(1);
});
