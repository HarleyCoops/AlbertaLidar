import type { LatLngLiteral } from '../types';

export interface LidarTile {
  tileName: string;
  projectName: string;
  provider: string;
  coordSystem: string;
  yearMin: number;
  yearMax: number | null;
  resolution: string;
  dtmUrl: string;
  dsmUrl: string;
  hillshadeUrl: string;
  slopeUrl: string;
  aspectUrl: string;
  tileAreaSqKm: number;
}

export interface LidarSearchResult {
  found: boolean;
  tiles: LidarTile[];
  coordinates: LatLngLiteral;
}

// Layer 2 = even UTM zones, Layer 3 = odd UTM zones
const TILE_LAYER_EVEN = 'https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/coverage_HRDEM_en/MapServer/2/query';
const TILE_LAYER_ODD = 'https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/coverage_HRDEM_en/MapServer/3/query';

export async function findLidarFiles(coords: LatLngLiteral): Promise<LidarSearchResult> {
  const params = new URLSearchParams({
    geometry: `${coords.lng},${coords.lat}`,
    geometryType: 'esriGeometryPoint',
    inSR: '4326',
    spatialRel: 'esriSpatialRelIntersects',
    outFields: 'tile_name,project_name,provider,coord_sys,year_min,year_max,ftp_dtm,ftp_dsm,ftp_dtmHS,ftp_dtmSlo,ftp_dtmAsp,SHAPE_Area',
    returnGeometry: 'false',
    f: 'json'
  });

  try {
    // Query both even and odd UTM zone layers in parallel
    const [evenResponse, oddResponse] = await Promise.all([
      fetch(`${TILE_LAYER_EVEN}?${params}`),
      fetch(`${TILE_LAYER_ODD}?${params}`)
    ]);

    if (!evenResponse.ok || !oddResponse.ok) {
      throw new Error('ESRI REST API request failed');
    }

    const [evenData, oddData] = await Promise.all([
      evenResponse.json(),
      oddResponse.json()
    ]);

    // Combine features from both layers
    const allFeatures = [
      ...(evenData.features || []),
      ...(oddData.features || [])
    ];

    const tiles: LidarTile[] = allFeatures.map((feature: any) => {
      const attrs = feature.attributes;
      const tileName = attrs.tile_name || '';

      // Extract resolution from tile name (e.g., "1m_utm11_e_21_165" -> "1m")
      const resMatch = tileName.match(/^(\d+m)/);
      const resolution = resMatch ? resMatch[1] : 'unknown';

      // Convert area from m² to km²
      const tileAreaSqKm = (attrs.SHAPE_Area || 0) / 1_000_000;

      return {
        tileName,
        projectName: attrs.project_name || 'Unknown Project',
        provider: attrs.provider || 'NRCan',
        coordSystem: attrs.coord_sys || '',
        yearMin: attrs.year_min || 0,
        yearMax: attrs.year_max || null,
        resolution,
        dtmUrl: attrs.ftp_dtm || '',
        dsmUrl: attrs.ftp_dsm || '',
        hillshadeUrl: attrs.ftp_dtmHS || '',
        slopeUrl: attrs.ftp_dtmSlo || '',
        aspectUrl: attrs.ftp_dtmAsp || '',
        tileAreaSqKm
      };
    });

    // Remove duplicates based on dtmUrl
    const uniqueTiles = tiles.filter((tile, index, self) =>
      index === self.findIndex(t => t.dtmUrl === tile.dtmUrl)
    );

    return {
      found: uniqueTiles.length > 0,
      tiles: uniqueTiles,
      coordinates: coords
    };
  } catch (error) {
    console.error('Error querying ESRI REST API:', error);
    throw new Error(
      error instanceof Error
        ? `Failed to query LiDAR database: ${error.message}`
        : 'Failed to query LiDAR database'
    );
  }
}
