
import React, { useRef, useCallback, useEffect } from 'react';
import { GoogleMap, useJsApiLoader, MarkerF } from '@react-google-maps/api';
import type { LatLngLiteral } from '../types';
import { ExclamationIcon, LocationMarkerIcon } from './icons';

declare namespace google.maps {
  type MapMouseEvent = any;
  const Point: any;
  type Map = any;
}

interface MapProps {
  onMapClick: (e: google.maps.MapMouseEvent) => void;
  markerPosition: LatLngLiteral | null;
}

const containerStyle = {
  width: '100%',
  height: '100%',
  backgroundColor: '#0a0a0a'
};

const albertaCenter = {
  lat: 53.9333,
  lng: -116.5765,
};

const mapOptions = {
  styles: [
    { elementType: 'geometry', stylers: [{ color: '#1a1c1e' }] },
    { elementType: 'labels.text.stroke', stylers: [{ color: '#1a1c1e' }] },
    { elementType: 'labels.text.fill', stylers: [{ color: '#746855' }] },
    { featureType: 'administrative.locality', elementType: 'labels.text.fill', stylers: [{ color: '#d59563' }] },
    { featureType: 'poi', elementType: 'labels.text.fill', stylers: [{ color: '#d59563' }] },
    { featureType: 'poi.park', elementType: 'geometry', stylers: [{ color: '#263c3f' }] },
    { featureType: 'road', elementType: 'geometry', stylers: [{ color: '#2c2f33' }] },
    { featureType: 'road', elementType: 'geometry.stroke', stylers: [{ color: '#212a37' }] },
    { featureType: 'road.highway', elementType: 'geometry', stylers: [{ color: '#3c4147' }] },
    { featureType: 'water', elementType: 'geometry', stylers: [{ color: '#0e1621' }] },
  ],
  mapTypeControl: true,
  mapTypeControlOptions: {
    position: 3, // TOP_RIGHT
  },
  streetViewControl: false,
  fullscreenControl: false,
  zoomControl: true,
  // Removed mapId to fallback to standard raster rendering which is more robust
};

const libraries: ("marker" | "drawing" | "geometry" | "localContext" | "places" | "visualization")[] = ["marker"];

const Map: React.FC<MapProps> = ({ onMapClick, markerPosition }) => {
  const apiKey = process.env.API_KEY;

  const { isLoaded, loadError } = useJsApiLoader({
    googleMapsApiKey: apiKey || '',
    libraries,
    enabled: !!apiKey // Only attempt to load if key exists
  });

  const mapRef = useRef<google.maps.Map | null>(null);

  const onLoad = useCallback((map: google.maps.Map) => {
    mapRef.current = map;
  }, []);

  const onUnmount = useCallback(() => {
    mapRef.current = null;
  }, []);

  const handleLocateMe = () => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          const pos = {
            lat: position.coords.latitude,
            lng: position.coords.longitude,
          };
          mapRef.current?.panTo(pos);
          mapRef.current?.setZoom(12);
        },
        (error) => {
          console.error("Geolocation error:", error);
          alert("Could not access your location. Check browser settings.");
        }
      );
    }
  };

  useEffect(() => {
    if (mapRef.current && markerPosition) {
      mapRef.current.panTo(markerPosition);
    }
  }, [markerPosition]);

  // Critical Error: Missing API Key
  if (!apiKey) {
    return (
      <div className="w-full h-full flex items-center justify-center bg-gray-950 p-6">
        <div className="text-center max-w-md p-8 bg-gray-900 border border-red-500/30 rounded-3xl shadow-2xl">
          <ExclamationIcon className="w-16 h-16 mx-auto text-red-500 mb-6" />
          <h2 className="text-2xl font-black text-white mb-4 uppercase tracking-tighter">Configuration Error</h2>
          <p className="text-gray-400 mb-6 text-sm leading-relaxed">
            The Google Maps API key is missing. The application cannot load the mapping engine.
          </p>
          <div className="p-4 bg-black/50 rounded-xl font-mono text-[10px] text-red-400/80 text-left">
            Error: process.env.API_KEY is undefined
          </div>
        </div>
      </div>
    );
  }

  // API Load Error
  if (loadError) {
    return (
      <div className="w-full h-full flex items-center justify-center bg-gray-950 p-6">
        <div className="text-center max-w-sm p-8 bg-gray-900 border border-red-500/30 rounded-3xl shadow-2xl">
          <ExclamationIcon className="w-16 h-16 mx-auto text-red-500 mb-6" />
          <h2 className="text-2xl font-black text-white mb-4 uppercase tracking-tighter">Connection Failed</h2>
          <p className="text-gray-400 mb-6 text-sm leading-relaxed">
            Unable to connect to Google Maps servers.
          </p>
          <div className="p-4 bg-black/50 rounded-xl font-mono text-[10px] text-red-400/80 text-left overflow-auto max-h-32">
            {loadError.message}
          </div>
          <button 
            onClick={() => window.location.reload()}
            className="mt-6 w-full py-3 bg-red-600/20 hover:bg-red-600/40 text-red-400 font-bold rounded-xl border border-red-500/20 transition-all uppercase tracking-widest text-xs"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return isLoaded ? (
    <div className="w-full h-full relative bg-[#0a0a0a]">
      <GoogleMap
        mapContainerStyle={containerStyle}
        center={albertaCenter}
        zoom={6}
        options={mapOptions}
        onClick={onMapClick}
        onLoad={onLoad}
        onUnmount={onUnmount}
      >
        {markerPosition && <MarkerF position={markerPosition} />}
      </GoogleMap>
      
      {/* Controls */}
      <div className="absolute top-4 left-4 z-10 flex flex-col gap-2">
        <button 
          onClick={handleLocateMe}
          className="p-3 bg-gray-900/95 hover:bg-cyan-600 text-white rounded-xl shadow-2xl border border-white/10 transition-all flex items-center justify-center group pointer-events-auto"
          title="Locate Me"
        >
          <LocationMarkerIcon className="w-5 h-5 group-hover:scale-110 transition-transform" />
        </button>
      </div>

      <div className="absolute bottom-8 left-1/2 -translate-x-1/2 z-10 pointer-events-none w-full px-4">
        <div className="max-w-max mx-auto px-6 py-3 bg-gray-950/90 backdrop-blur-xl rounded-full border border-white/10 shadow-2xl flex items-center gap-3">
          <div className="w-2 h-2 rounded-full bg-cyan-500 animate-pulse"></div>
          <span className="text-[10px] font-bold text-white uppercase tracking-[0.2em] whitespace-nowrap">
            Drop pin for LiDAR scan
          </span>
        </div>
      </div>
    </div>
  ) : (
    <div className="w-full h-full flex items-center justify-center bg-gray-950">
      <div className="flex flex-col items-center gap-6">
        <div className="relative">
          <div className="w-20 h-20 rounded-full border-4 border-gray-800 border-t-cyan-500 animate-spin"></div>
          <div className="absolute inset-0 flex items-center justify-center">
            <LocationMarkerIcon className="w-8 h-8 text-cyan-500/50" />
          </div>
        </div>
        <div className="text-center">
          <p className="text-[10px] font-bold text-gray-500 uppercase tracking-[0.4em] mb-1">Loading Geospatial Grid</p>
          <p className="text-[8px] text-gray-700 font-mono">Initializing Maps JavaScript API...</p>
        </div>
      </div>
    </div>
  );
};

export default Map;
