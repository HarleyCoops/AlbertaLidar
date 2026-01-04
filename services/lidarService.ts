import type { LatLngLiteral } from '../types';

export interface LidarProject {
  projectName: string;
  provider: string;
  yearMin: number;
  yearMax: number | null;
  coordinateSystems: CoordinateSystemData[];
}

export interface CoordinateSystemData {
  name: string;
  ftpDtm: string;
  ftpDsm: string;
}

export interface LidarSearchResult {
  found: boolean;
  projects: LidarProject[];
  numberMatched: number;
}

const ESRI_REST_URL = 'https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/coverage_HRDEM_en/MapServer/5/query';

export async function findLidarFiles(coords: LatLngLiteral): Promise<LidarSearchResult> {
  const params = new URLSearchParams({
    geometry: `${coords.lng},${coords.lat}`,
    geometryType: 'esriGeometryPoint',
    inSR: '4326',
    spatialRel: 'esriSpatialRelIntersects',
    outFields: 'project_name,provider,year_min,year_max,coord_sys1,ftp_dtm1,ftp_dsm1,coord_sys2,ftp_dtm2,ftp_dsm2,coord_sys3,ftp_dtm3,ftp_dsm3',
    returnGeometry: 'false',
    f: 'json'
  });

  try {
    const response = await fetch(`${ESRI_REST_URL}?${params}`);

    if (!response.ok) {
      throw new Error(`ESRI REST API returned ${response.status}: ${response.statusText}`);
    }

    const data = await response.json();

    if (data.error) {
      throw new Error(data.error.message || 'ESRI REST API error');
    }

    const projects: LidarProject[] = (data.features || []).map((feature: any) => {
      const attrs = feature.attributes;
      const coordinateSystems: CoordinateSystemData[] = [];

      // Add coordinate systems that have data
      if (attrs.coord_sys1 && attrs.ftp_dtm1) {
        coordinateSystems.push({
          name: attrs.coord_sys1,
          ftpDtm: attrs.ftp_dtm1,
          ftpDsm: attrs.ftp_dsm1 || ''
        });
      }
      if (attrs.coord_sys2 && attrs.ftp_dtm2) {
        coordinateSystems.push({
          name: attrs.coord_sys2,
          ftpDtm: attrs.ftp_dtm2,
          ftpDsm: attrs.ftp_dsm2 || ''
        });
      }
      if (attrs.coord_sys3 && attrs.ftp_dtm3) {
        coordinateSystems.push({
          name: attrs.coord_sys3,
          ftpDtm: attrs.ftp_dtm3,
          ftpDsm: attrs.ftp_dsm3 || ''
        });
      }

      return {
        projectName: attrs.project_name || 'Unknown Project',
        provider: attrs.provider || 'Unknown',
        yearMin: attrs.year_min || 0,
        yearMax: attrs.year_max || null,
        coordinateSystems
      };
    });

    return {
      found: projects.length > 0,
      projects,
      numberMatched: projects.length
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
