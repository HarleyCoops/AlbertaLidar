import React, { useState, useCallback, useEffect } from 'react';
import CesiumMap from './components/CesiumMap';
import ResultsPanel from './components/ResultsPanel';
import type { LatLngLiteral } from './types';
import { findLidarFiles, type LidarSearchResult } from './services/lidarService';

const App: React.FC = () => {
  const [markerPosition, setMarkerPosition] = useState<LatLngLiteral | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [lidarData, setLidarData] = useState<LidarSearchResult | null>(null);

  const handleMapClick = useCallback((coords: LatLngLiteral) => {
    setMarkerPosition(coords);
    setLidarData(null);
    setError(null);
  }, []);

  const fetchLidarData = useCallback(async (position: LatLngLiteral) => {
    setIsLoading(true);
    setError(null);
    try {
      const result = await findLidarFiles(position);
      setLidarData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unknown error occurred.');
      setLidarData(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (markerPosition) {
      fetchLidarData(markerPosition);
    }
  }, [markerPosition, fetchLidarData]);


  return (
    <div className="min-h-screen bg-gray-900 text-gray-200 flex flex-col md:flex-row font-sans">
      <main className="flex-grow h-screen md:w-2/3 flex flex-col">
        <CesiumMap
          onMapClick={handleMapClick}
          markerPosition={markerPosition}
        />
      </main>
      <aside className="w-full md:w-1/3 bg-gray-800 shadow-2xl overflow-y-auto h-screen">
        <ResultsPanel
          isLoading={isLoading}
          error={error}
          data={lidarData}
          selectedLocation={markerPosition}
        />
      </aside>
    </div>
  );
};

export default App;
