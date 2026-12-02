export interface LatLngLiteral {
  lat: number;
  lng: number;
}

export interface LidarData {
  projectName: string;
  demUrl: string;
  dsmUrl: string;
  reasoning: string;
}

export interface DrapeConfig {
  slug: string;
  layer: 'lrm_hillshade' | 'landforms';
  opacity: number;
  bounds: [number, number, number, number]; // [west, south, east, north]
  url: string;
}

export interface PresetItem {
  id: string;
  name: string;
  subtitle: string;
  lat: number;
  lon: number;
  half_size_m: number;
  slug?: string;
  geojson?: any;
}
