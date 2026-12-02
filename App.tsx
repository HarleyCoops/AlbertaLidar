import React, { useState, useCallback, useEffect, useRef } from 'react';
import CesiumMap from './components/CesiumMap';
import ResultsPanel from './components/ResultsPanel';
import type { DrapeConfig, LatLngLiteral, PresetItem } from './types';
import {
  fetchPresets,
  findLidarFiles,
  type LidarSearchResult,
} from './services/lidarService';

function computeGeoJsonCenter(gj: any): LatLngLiteral | null {
  try {
    const coords: number[][] = [];
    const walk = (node: any) => {
      if (!node) return;
      if (Array.isArray(node)) {
        if (typeof node[0] === 'number' && typeof node[1] === 'number') {
          coords.push(node as number[]);
        } else {
          node.forEach(walk);
        }
      } else if (node.type === 'FeatureCollection') {
        (node.features || []).forEach(walk);
      } else if (node.type === 'Feature') {
        walk(node.geometry);
      } else if (node.coordinates) {
        walk(node.coordinates);
      }
    };
    walk(gj);
    if (!coords.length) return null;
    let minLon = Infinity,
      maxLon = -Infinity,
      minLat = Infinity,
      maxLat = -Infinity;
    for (const [lon, lat] of coords) {
      if (lon < minLon) minLon = lon;
      if (lon > maxLon) maxLon = lon;
      if (lat < minLat) minLat = lat;
      if (lat > maxLat) maxLat = lat;
    }
    return { lat: (minLat + maxLat) / 2, lng: (minLon + maxLon) / 2 };
  } catch {
    return null;
  }
}

const App: React.FC = () => {
  const [markerPosition, setMarkerPosition] = useState<LatLngLiteral | null>(null);
  const [halfSizeM, setHalfSizeM] = useState<number>(500);
  const [activeAoiGeoJson, setActiveAoiGeoJson] = useState<any | null>(null);
  const [activeAoiLabel, setActiveAoiLabel] = useState<string | null>(null);
  const [drapeConfig, setDrapeConfig] = useState<DrapeConfig | null>(null);
  const [presets, setPresets] = useState<PresetItem[]>([]);

  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [lidarData, setLidarData] = useState<LidarSearchResult | null>(null);

  const latestRequestRef = useRef(0);

  useEffect(() => {
    fetchPresets().then(setPresets);
  }, []);

  const handleMapClick = useCallback((coords: LatLngLiteral) => {
    setMarkerPosition(coords);
    setLidarData(null);
    setError(null);
  }, []);

  const handleJumpToCoords = useCallback((coords: LatLngLiteral, nextHalfSize?: number) => {
    if (nextHalfSize) setHalfSizeM(nextHalfSize);
    setMarkerPosition(coords);
    setLidarData(null);
    setError(null);
  }, []);

  const handleSelectPreset = useCallback((preset: PresetItem) => {
    setHalfSizeM(preset.half_size_m || 500);
    if (preset.geojson) {
      setActiveAoiGeoJson(preset.geojson);
      setActiveAoiLabel(preset.name);
    } else {
      setActiveAoiGeoJson(null);
      setActiveAoiLabel(null);
    }
    setMarkerPosition({ lat: preset.lat, lng: preset.lon });
    setLidarData(null);
    setError(null);
  }, []);

  const handleUploadGeoJson = useCallback((geojson: any, label: string) => {
    setActiveAoiGeoJson(geojson);
    setActiveAoiLabel(label);
    const center = computeGeoJsonCenter(geojson);
    if (center) {
      setHalfSizeM(2500);
      setMarkerPosition(center);
      setLidarData(null);
      setError(null);
    }
  }, []);

  const fetchLidarData = useCallback(
    async (position: LatLngLiteral, windowHalfM: number, aoi: any | null) => {
      const requestId = ++latestRequestRef.current;
      setIsLoading(true);
      setError(null);
      try {
        const result = await findLidarFiles(position, windowHalfM, aoi);
        if (requestId !== latestRequestRef.current) return;
        setLidarData(result);
      } catch (err) {
        if (requestId !== latestRequestRef.current) return;
        setError(err instanceof Error ? err.message : 'An unknown error occurred.');
        setLidarData(null);
      } finally {
        if (requestId === latestRequestRef.current) setIsLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    if (markerPosition) {
      fetchLidarData(markerPosition, halfSizeM, activeAoiGeoJson);
    }
  }, [markerPosition, halfSizeM, activeAoiGeoJson, fetchLidarData]);

  return (
    <div className="min-h-screen bg-[#0d1117] text-gray-200 flex flex-col md:flex-row font-sans">
      <main className="flex-grow h-[58vh] md:h-screen md:w-2/3 flex flex-col">
        <CesiumMap
          onMapClick={handleMapClick}
          onSelectPreset={handleSelectPreset}
          onUploadGeoJson={handleUploadGeoJson}
          markerPosition={markerPosition}
          halfSizeM={halfSizeM}
          activeAoiGeoJson={activeAoiGeoJson}
          drapeConfig={drapeConfig}
          onChangeDrape={setDrapeConfig}
          presets={presets}
        />
      </main>
      <aside className="w-full md:w-1/3 md:max-w-[480px] bg-[#0d1117] border-l border-gray-800 shadow-2xl overflow-y-auto md:h-screen">
        <ResultsPanel
          isLoading={isLoading}
          error={error}
          data={lidarData}
          selectedLocation={markerPosition}
          halfSizeM={halfSizeM}
          onChangeHalfSizeM={setHalfSizeM}
          activeAoiGeoJson={activeAoiGeoJson}
          activeAoiLabel={activeAoiLabel}
          onClearAoi={() => {
            setActiveAoiGeoJson(null);
            setActiveAoiLabel(null);
          }}
          onJumpToCoords={handleJumpToCoords}
          drapeConfig={drapeConfig}
          onChangeDrape={setDrapeConfig}
          presets={presets}
          onSelectPreset={handleSelectPreset}
        />
      </aside>
    </div>
  );
};

export default App;
