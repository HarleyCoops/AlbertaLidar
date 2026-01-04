
import React, { useState, useCallback, useEffect } from 'react';
import Map from './components/Map';
import ResultsPanel from './components/ResultsPanel';
import type { LidarData, LatLngLiteral } from './types';
import { findLidarFile } from './services/geminiService';

declare namespace google.maps {
  type MapMouseEvent = any;
}

const App: React.FC = () => {
  const [markerPosition, setMarkerPosition] = useState<LatLngLiteral | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [lidarData, setLidarData] = useState<LidarData | null>(null);

  const handleMapClick = useCallback((e: google.maps.MapMouseEvent) => {
    if (e.latLng) {
      const newPosition = {
        lat: e.latLng.lat(),
        lng: e.latLng.lng(),
      };
      setMarkerPosition(newPosition);
      setLidarData(null);
      setError(null);
    }
  }, []);
  
  const fetchLidarData = useCallback(async (position: LatLngLiteral) => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await findLidarFile(position);
      setLidarData(data);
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
    <div className="flex flex-col md:flex-row h-screen w-screen overflow-hidden bg-black text-gray-200 font-sans">
      {/* Map Container - Top on mobile (60%), Left-Fill on desktop */}
      <div className="relative w-full h-[60%] md:h-full md:flex-1 z-0">
          <Map
            onMapClick={handleMapClick}
            markerPosition={markerPosition}
          />
      </div>
      
      {/* Sidebar - Bottom on mobile (40%), Right on desktop */}
      <div className="w-full h-[40%] md:h-full md:w-[450px] bg-gray-900 shadow-2xl overflow-y-auto z-10 border-t md:border-t-0 md:border-l border-gray-800">
          <ResultsPanel 
            isLoading={isLoading}
            error={error}
            data={lidarData}
            selectedLocation={markerPosition}
          />
      </div>
    </div>
  );
};

export default App;
