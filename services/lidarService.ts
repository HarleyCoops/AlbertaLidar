import type { LatLngLiteral, PresetItem } from '../types';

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

export interface CopcTileHit {
  tile: string;
  project: string;
  provider: string;
  url: string;
  density_pts_m2?: number | null;
  year?: number | null;
}

export interface NearestLidarInfo {
  tile: string;
  project: string;
  provider: string;
  url: string;
  distance_m: number;
  distance_km: number;
  bearing_deg: number;
  direction: string;
  centroid_lat: number;
  centroid_lon: number;
  density_pts_m2?: number | null;
  year?: number | null;
}

export interface LocationAudit {
  center: { lat: number; lon: number };
  utm: { epsg: number; zone: number };
  wgs84_bounds: [number, number, number, number];
  area_km2: number;
  borden: {
    code: string;
    bounds: { west: number; south: number; east: number; north: number };
  };
  verdict: 'COVERED_POINTCLOUD' | 'PARTIAL_POINTCLOUD' | 'COVERED_HRDEM_RASTER' | 'LIDAR_GAP_REGIONAL_DEM';
  recommended_tier: 'copc_pointcloud' | 'hrdem_1m' | 'mrdem_30m';
  canelevation_copc: {
    exact_point_covered: boolean;
    window_coverage_fraction: number;
    tile_count: number;
    projects: string[];
    max_density_pts_m2: number | null;
    tiles: CopcTileHit[];
    nearest_tile: NearestLidarInfo | null;
    index_last_modified?: string | null;
  };
  hrdem_cog: {
    available: boolean;
    assets: Array<{
      collection: string;
      id: string;
      dtm_url: string;
      dsm_url?: string;
      valid_fraction: number;
      resolution_m: number;
      elevation_range_m?: [number, number] | null;
    }>;
  };
  mrdem_30m_fallback: {
    available: boolean;
    dtm_url: string;
    dsm_url: string;
    resolution_m: number;
  };
  geodiscover_alberta?: {
    total: number;
    records: Array<{ title: string; link?: string; kind: string }>;
  };
  google_earth_url: string;
}

export interface LidarSearchResult {
  found: boolean;
  tiles: LidarTile[];
  coordinates: LatLngLiteral;
  audit?: LocationAudit | null;
  backendOnline?: boolean;
}

export interface SiloMeta {
  site: string;
  slug?: string;
  borden: string;
  lat: number;
  lon: number;
  tier?: 'copc_pointcloud' | 'hrdem_1m' | 'mrdem_30m';
  verdict?: string;
  data_product?: string;
  project: string | null;
  tile?: string;
  tile_url?: string;
  tile_urls?: string[];
  epsg: number;
  utm_zone?: number;
  box: number[];
  wgs84_bounds?: [number, number, number, number];
  half_size_m?: number;
  grid_resolution_m?: number;
  native_resolution_m?: number;
  points: number;
  density_pts_m2: number;
  ground_fraction: number;
  elevation_range_m?: [number, number];
  relief_m?: number;
  n_detections: number;
  n_pits?: number;
  n_compounds?: number;
  n_rings?: number;
  nearest_lidar?: NearestLidarInfo | null;
  drape_overlays?: {
    lrm_hillshade: string;
    landforms: string;
    wgs84_bounds: [number, number, number, number];
  };
  google_earth_url?: string;
  elapsed_s?: number;
  caveat: string;
}

export interface SiloRecord {
  slug: string;
  silo: SiloMeta;
  artifacts: string[];
  detections: any;
}

export interface Web3DPayload {
  slug: string;
  name: string;
  tier: string;
  width_m: number;
  height_m: number;
  grid_cols: number;
  grid_rows: number;
  z_min_m: number;
  z_max_m: number;
  elevations: number[][];
  colors_rgb: number[][][];
  points: number[][];
  pits: Array<{ local: [number, number]; depth_m: number; area_m2: number; shape_class?: string }>;
  rings: Array<{ local: [number, number]; radius_m: number; score: number }>;
}

export interface GeocodeHit {
  name: string;
  kind: string;
  lat: number;
  lon: number;
  slug?: string;
  bbox?: [number, number, number, number];
}

// Layer 2 = even UTM zones, Layer 3 = odd UTM zones
const TILE_LAYER_EVEN =
  'https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/coverage_HRDEM_en/MapServer/2/query';
const TILE_LAYER_ODD =
  'https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/coverage_HRDEM_en/MapServer/3/query';

const API_BASE = '';

export function encodeBordenClient(lat: number, lon: number): {
  code: string;
  bounds: { west: number; south: number; east: number; north: number };
} {
  const L = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
  const laMajor = Math.floor((lat - 42.0) / 2);
  const loMajor = Math.floor((-lon - 52.0) / 4);
  const laMinor = Math.floor(((((lat - 42.0) % 2) + 2) % 2) * 6);
  const loMinor = Math.floor(((((-lon - 52.0) % 4) + 4) % 4) * 6);
  if (laMajor < 0 || laMajor >= 26 || loMajor < 0 || loMajor >= 26) {
    return { code: 'N/A', bounds: { west: lon - 0.08, south: lat - 0.08, east: lon + 0.08, north: lat + 0.08 } };
  }
  const code = `${L[laMajor]}${L[laMinor].toLowerCase()}${L[loMajor]}${L[loMinor].toLowerCase()}`;
  const south = 42.0 + laMajor * 2 + laMinor * (10 / 60);
  const east = -52.0 - loMajor * 4 - loMinor * (10 / 60);
  return {
    code,
    bounds: { west: east - 10 / 60, south, east, north: south + 10 / 60 },
  };
}

export function buildEarthUrl(lat: number, lon: number, eyeM = 1200): string {
  return `https://earth.google.com/web/@${lat.toFixed(6)},${lon.toFixed(6)},${Math.round(eyeM)}a,${Math.round(
    eyeM * 1.6
  )}d,35y,0h,0t,0r`;
}

export function artifactUrl(slug: string, filename: string, cacheBust?: number): string {
  const q = cacheBust ? `?t=${cacheBust}` : '';
  return `${API_BASE}/v1/sites/${encodeURIComponent(slug)}/artifacts/${encodeURIComponent(filename)}${q}`;
}

export async function checkBackendHealth(): Promise<{
  available: boolean;
  silos?: number;
  index_last_modified?: string;
}> {
  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 2500);
    const res = await fetch(`${API_BASE}/health`, { signal: ctrl.signal });
    clearTimeout(timer);
    if (!res.ok) return { available: false };
    const j = await res.json();
    return { available: Boolean(j.ok), silos: j.silos, index_last_modified: j.index_last_modified };
  } catch {
    return { available: false };
  }
}

export async function findHrdemFiles(coords: LatLngLiteral): Promise<{ found: boolean; tiles: LidarTile[] }> {
  const params = new URLSearchParams({
    geometry: `${coords.lng},${coords.lat}`,
    geometryType: 'esriGeometryPoint',
    inSR: '4326',
    spatialRel: 'esriSpatialRelIntersects',
    outFields:
      'tile_name,project_name,provider,coord_sys,year_min,year_max,ftp_dtm,ftp_dsm,ftp_dtmHS,ftp_dtmSlo,ftp_dtmAsp,SHAPE_Area',
    returnGeometry: 'false',
    f: 'json',
  });

  const [evenResponse, oddResponse] = await Promise.all([
    fetch(`${TILE_LAYER_EVEN}?${params}`),
    fetch(`${TILE_LAYER_ODD}?${params}`),
  ]);

  if (!evenResponse.ok || !oddResponse.ok) {
    throw new Error('ESRI REST API request failed');
  }

  const [evenData, oddData] = await Promise.all([evenResponse.json(), oddResponse.json()]);
  const apiError = evenData.error || oddData.error;
  if (apiError) {
    throw new Error(apiError.message || 'ESRI REST API returned an error');
  }

  const allFeatures = [...(evenData.features || []), ...(oddData.features || [])];
  const tiles: LidarTile[] = allFeatures.map((feature: any) => {
    const attrs = feature.attributes;
    const tileName = attrs.tile_name || '';
    const resMatch = tileName.match(/^(\d+m)/);
    return {
      tileName,
      projectName: attrs.project_name || 'Unknown Project',
      provider: attrs.provider || 'NRCan',
      coordSystem: attrs.coord_sys || '',
      yearMin: attrs.year_min || 0,
      yearMax: attrs.year_max || null,
      resolution: resMatch ? resMatch[1] : 'unknown',
      dtmUrl: attrs.ftp_dtm || '',
      dsmUrl: attrs.ftp_dsm || '',
      hillshadeUrl: attrs.ftp_dtmHS || '',
      slopeUrl: attrs.ftp_dtmSlo || '',
      aspectUrl: attrs.ftp_dtmAsp || '',
      tileAreaSqKm: (attrs.SHAPE_Area || 0) / 1_000_000,
    };
  });

  const uniqueTiles = tiles.filter(
    (tile, index, self) => index === self.findIndex((t) => t.dtmUrl === tile.dtmUrl)
  );

  return { found: uniqueTiles.length > 0, tiles: uniqueTiles };
}

export async function auditLocation(
  coords: LatLngLiteral,
  halfSizeM = 500,
  geojsonAoi?: any
): Promise<{ audit: LocationAudit | null; backendOnline: boolean }> {
  try {
    let res: Response;
    if (geojsonAoi) {
      res = await fetch(`${API_BASE}/v1/audit`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          lat: coords.lat,
          lon: coords.lng,
          half_size_m: halfSizeM,
          geojson_aoi: geojsonAoi,
          include_geodiscover: true,
        }),
      });
    } else {
      const qs = new URLSearchParams({
        lat: String(coords.lat),
        lon: String(coords.lng),
        half_size_m: String(halfSizeM),
        include_geodiscover: 'true',
      });
      res = await fetch(`${API_BASE}/v1/audit?${qs}`);
    }
    if (res.ok) {
      const audit: LocationAudit = await res.json();
      return { audit, backendOnline: true };
    }
  } catch {
    // Backend offline -> static client fallback below
  }

  const borden = encodeBordenClient(coords.lat, coords.lng);
  const dLat = halfSizeM / 111_320;
  const dLon = halfSizeM / (111_320 * Math.max(0.2, Math.cos((coords.lat * Math.PI) / 180)));
  const zone = Math.floor((coords.lng + 180) / 6) + 1;
  return {
    backendOnline: false,
    audit: {
      center: { lat: coords.lat, lon: coords.lng },
      utm: { epsg: zone === 11 ? 2955 : 2956, zone },
      wgs84_bounds: [coords.lng - dLon, coords.lat - dLat, coords.lng + dLon, coords.lat + dLat],
      area_km2: Number((((2 * halfSizeM) ** 2) / 1e6).toFixed(3)),
      borden,
      verdict: 'LIDAR_GAP_REGIONAL_DEM',
      recommended_tier: 'mrdem_30m',
      canelevation_copc: {
        exact_point_covered: false,
        window_coverage_fraction: 0,
        tile_count: 0,
        projects: [],
        max_density_pts_m2: null,
        tiles: [],
        nearest_tile: null,
      },
      hrdem_cog: { available: false, assets: [] },
      mrdem_30m_fallback: {
        available: true,
        dtm_url: 'https://canelevation-dem.s3.ca-central-1.amazonaws.com/mrdem-30/mrdem-30-dtm.tif',
        dsm_url: 'https://canelevation-dem.s3.ca-central-1.amazonaws.com/mrdem-30/mrdem-30-dsm.tif',
        resolution_m: 30,
      },
      google_earth_url: buildEarthUrl(coords.lat, coords.lng, Math.max(800, halfSizeM * 2.4)),
    },
  };
}

export async function findLidarFiles(
  coords: LatLngLiteral,
  halfSizeM = 500,
  geojsonAoi?: any
): Promise<LidarSearchResult> {
  const [hrdemSettled, auditRes] = await Promise.allSettled([
    findHrdemFiles(coords),
    auditLocation(coords, halfSizeM, geojsonAoi),
  ]);

  const hrdem = hrdemSettled.status === 'fulfilled' ? hrdemSettled.value : { found: false, tiles: [] };
  const auditInfo =
    auditRes.status === 'fulfilled' ? auditRes.value : { audit: null, backendOnline: false };

  if (hrdemSettled.status === 'rejected' && !auditInfo.backendOnline) {
    throw new Error(
      hrdemSettled.reason instanceof Error
        ? `Failed to query LiDAR database: ${hrdemSettled.reason.message}`
        : 'Failed to query LiDAR database'
    );
  }

  // Upgrade static fallback verdict if HRDEM ESRI found 1m tiles while backend is offline
  if (!auditInfo.backendOnline && auditInfo.audit && hrdem.found) {
    auditInfo.audit.verdict = 'COVERED_HRDEM_RASTER';
    auditInfo.audit.recommended_tier = 'hrdem_1m';
  }

  const hasAny =
    hrdem.found ||
    Boolean(auditInfo.audit?.canelevation_copc.tile_count) ||
    Boolean(auditInfo.audit?.hrdem_cog.available);

  return {
    found: hasAny,
    tiles: hrdem.tiles,
    coordinates: coords,
    audit: auditInfo.audit,
    backendOnline: auditInfo.backendOnline,
  };
}

export async function exploreLocation(
  params: {
    lat: number;
    lon: number;
    halfSizeM: number;
    name?: string;
    slug?: string;
    preferTier?: string;
    geojsonAoi?: any;
  },
  onStage?: (stage: string) => void
): Promise<SiloRecord> {
  const startRes = await fetch(`${API_BASE}/v1/explore`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      lat: params.lat,
      lon: params.lon,
      half_size_m: params.halfSizeM,
      name: params.name || undefined,
      slug: params.slug || undefined,
      prefer_tier: params.preferTier || 'auto',
      geojson_aoi: params.geojsonAoi || undefined,
      sync: false,
    }),
  });

  if (!startRes.ok) {
    const errText = await startRes.text();
    throw new Error(`Explore start failed: ${errText}`);
  }
  const jobInfo = await startRes.json();
  if (jobInfo.status === 'done' && jobInfo.result) {
    return jobInfo.result as SiloRecord;
  }

  const jobId = jobInfo.job_id;
  for (let i = 0; i < 180; i++) {
    await new Promise((r) => setTimeout(r, 1100));
    const pollRes = await fetch(`${API_BASE}/v1/jobs/${encodeURIComponent(jobId)}`);
    if (!pollRes.ok) continue;
    const status = await pollRes.json();
    if (status.stage && onStage) {
      onStage(status.stage);
    }
    if (status.status === 'done' && status.result) {
      return status.result as SiloRecord;
    }
    if (status.status === 'failed') {
      throw new Error(status.error || 'Exploration pipeline failed');
    }
  }
  throw new Error('Exploration job timed out after 3 minutes');
}

export async function fetchSilo(slug: string): Promise<SiloRecord | null> {
  try {
    const res = await fetch(`${API_BASE}/v1/sites/${encodeURIComponent(slug)}`);
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function fetchSilos(): Promise<Array<{ slug: string; silo: SiloMeta; artifacts: string[] }>> {
  try {
    const res = await fetch(`${API_BASE}/v1/silos`);
    if (!res.ok) return [];
    return await res.json();
  } catch {
    return [];
  }
}

export async function fetchPresets(): Promise<PresetItem[]> {
  try {
    const res = await fetch(`${API_BASE}/v1/presets`);
    if (res.ok) return await res.json();
  } catch {
    // static fallback presets
  }
  return [
    {
      id: 'ghost_envelope',
      name: 'Ghost River PLUZ Study Envelope (148.45 km²)',
      subtitle: 'Eastern Slopes Foothills study area — Twps 26–27 Rges 7–9 W5M',
      lat: 51.28322,
      lon: -115.07237,
      half_size_m: 6000,
      slug: 'ghost_envelope_overview',
    },
    {
      id: 'ghost_crossing',
      name: 'Ghost River Crossing',
      subtitle: 'Ghost PLUZ crossing & valley benches',
      lat: 51.28042,
      lon: -115.14481,
      half_size_m: 1500,
      slug: 'ghost_river_crossing',
    },
    {
      id: 'old_bow_fort_f1',
      name: 'Old Bow Fort (F1 Candidate)',
      subtitle: 'Upper Bow River 2015 COPC (16 pts/m²)',
      lat: 51.143114,
      lon: -114.994567,
      half_size_m: 300,
      slug: 'old_bow_fort',
    },
    {
      id: 'fort_george',
      name: 'Fort George & Buckingham House (1792)',
      subtitle: 'Frog Lake 2024 COPC (21.2 pts/m²)',
      lat: 53.8667,
      lon: -110.7667,
      half_size_m: 300,
      slug: 'fort_george_nwc_1792',
    },
    {
      id: 'paskapoo_slopes',
      name: 'Paskapoo Slopes (Calgary West 2020)',
      subtitle: '106.6 pts/m² — densest public LiDAR in Alberta',
      lat: 51.07,
      lon: -114.2,
      half_size_m: 300,
      slug: 'paskapoo_slopes_calgary',
    },
  ];
}

export async function fetchProjectsGeoJson(): Promise<any | null> {
  try {
    const res = await fetch(`${API_BASE}/v1/projects-geojson`);
    if (res.ok) return await res.json();
  } catch {
    // fallback for static hosting
  }
  try {
    const res = await fetch('/pipeline/ab_all_projects_full.geojson');
    if (res.ok) return await res.json();
  } catch {
    // ignore
  }
  return null;
}

export async function geocodeQuery(q: string): Promise<GeocodeHit[]> {
  try {
    const res = await fetch(`${API_BASE}/v1/geocode?q=${encodeURIComponent(q)}`);
    if (res.ok) {
      const j = await res.json();
      return j.results || [];
    }
  } catch {
    // fallback direct coordinate + CGNDB query
  }
  const m = q
    .trim()
    .match(/^\s*([+-]?\d+(?:\.\d+)?)\s*[,\s]+\s*([+-]?\d+(?:\.\d+)?)\s*$/);
  if (m) {
    let lat = parseFloat(m[1]);
    let lon = parseFloat(m[2]);
    if (lon > 40 && Math.abs(lat) >= 40) lon = -lon;
    return [{ name: `${lat.toFixed(5)}°, ${lon.toFixed(5)}°`, kind: 'coordinate', lat, lon }];
  }
  try {
    const r = await fetch(
      `https://geogratis.gc.ca/services/geoname/en/geonames.json?q=${encodeURIComponent(q)}&province=48&num=6`
    );
    if (r.ok) {
      const j = await r.json();
      return (j.items || []).map((it: any) => ({
        name: `${it.name} (${it.province?.code || 'AB'})`,
        kind: (it.concise?.code || 'place').toLowerCase(),
        lat: Number(it.latitude),
        lon: Number(it.longitude),
      }));
    }
  } catch {
    // ignore
  }
  return [];
}

export async function fetchWeb3D(slug: string, cacheBust?: number): Promise<Web3DPayload | null> {
  try {
    const res = await fetch(artifactUrl(slug, 'terrain_web3d.json', cacheBust));
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function rerunDetector(
  slug: string,
  pitDepthM: number,
  minAreaM2: number,
  maxAreaM2: number
): Promise<{ n_detections: number; detections: any[] }> {
  const res = await fetch(`${API_BASE}/v1/detect`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      site: slug,
      pit_depth_m: pitDepthM,
      min_area_m2: minAreaM2,
      max_area_m2: maxAreaM2,
    }),
  });
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}
