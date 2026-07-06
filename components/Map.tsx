import React, { useRef, useCallback, useEffect } from 'react';
import { GoogleMap, useJsApiLoader, MarkerF } from '@react-google-maps/api';
import type { LatLngLiteral } from '../types';
import { ExclamationIcon } from './icons';

// Fix: Replaced `declare const` with `declare namespace` to correctly define the google.maps types for TypeScript.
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
};

const albertaCenter = {
  lat: 55.0,
  lng: -115.0,
};

const mapOptions = {
  styles: [
    { elementType: 'geometry', stylers: [{ color: '#242f3e' }] },
    { elementType: 'labels.text.stroke', stylers: [{ color: '#242f3e' }] },
    { elementType: 'labels.text.fill', stylers: [{ color: '#746855' }] },
    {
      featureType: 'administrative.locality',
      elementType: 'labels.text.fill',
      stylers: [{ color: '#d59563' }],
    },
    {
      featureType: 'poi',
      elementType: 'labels.text.fill',
      stylers: [{ color: '#d59563' }],
    },
    {
      featureType: 'poi.park',
      elementType: 'geometry',
      stylers: [{ color: '#263c3f' }],
    },
    {
      featureType: 'poi.park',
      elementType: 'labels.text.fill',
      stylers: [{ color: '#6b9a76' }],
    },
    {
      featureType: 'road',
      elementType: 'geometry',
      stylers: [{ color: '#38414e' }],
    },
    {
      featureType: 'road',
      elementType: 'geometry.stroke',
      stylers: [{ color: '#212a37' }],
    },
    {
      featureType: 'road',
      elementType: 'labels.text.fill',
      stylers: [{ color: '#9ca5b3' }],
    },
    {
      featureType: 'road.highway',
      elementType: 'geometry',
      stylers: [{ color: '#746855' }],
    },
    {
      featureType: 'road.highway',
      elementType: 'geometry.stroke',
      stylers: [{ color: '#1f2835' }],
    },
    {
      featureType: 'road.highway',
      elementType: 'labels.text.fill',
      stylers: [{ color: '#f3d19c' }],
    },
    {
      featureType: 'transit',
      elementType: 'geometry',
      stylers: [{ color: '#2f3948' }],
    },
    {
      featureType: 'transit.station',
      elementType: 'labels.text.fill',
      stylers: [{ color: '#d59563' }],
    },
    {
      featureType: 'water',
      elementType: 'geometry',
      stylers: [{ color: '#17263c' }],
    },
    {
      featureType: 'water',
      elementType: 'labels.text.fill',
      stylers: [{ color: '#515c6d' }],
    },
    {
      featureType: 'water',
      elementType: 'labels.text.stroke',
      stylers: [{ color: '#17263c' }],
    },
  ],
  mapTypeControl: false,
  streetViewControl: false,
  fullscreenControl: false,
  zoomControl: true, // Enable zoom controls
};

const Map: React.FC<MapProps> = ({ onMapClick, markerPosition }) => {
  const { isLoaded, loadError } = useJsApiLoader({
    googleMapsApiKey: process.env.REACT_APP_GOOGLE_MAPS_API_KEY || '',
  });

  const mapRef = useRef<google.maps.Map | null>(null);

  const onLoad = useCallback((map: google.maps.Map) => {
    mapRef.current = map;
  }, []);

  const onUnmount = useCallback(() => {
    mapRef.current = null;
  }, []);

  useEffect(() => {
    if (mapRef.current && markerPosition) {
      mapRef.current.panTo(markerPosition);
      mapRef.current.setZoom(15); // Auto-zoom to a detailed level
    }
  }, [markerPosition]);


  if (loadError) {
    return (
      <div className="flex items-center justify-center h-full bg-gray-800 p-4">
        <div className="text-center max-w-lg p-6 bg-red-900/50 border border-red-700 rounded-lg">
          <ExclamationIcon className="w-12 h-12 mx-auto text-red-400 mb-4" />
          <h2 className="text-xl font-bold text-red-300 mb-2">Google Maps Failed to Load</h2>
          <p className="text-red-400 mb-4">
            The map could not be displayed. This is usually due to an issue with the Google Maps API key configuration.
          </p>
          <div className="text-left text-sm text-gray-300 bg-gray-800/50 p-4 rounded-md">
            <h3 className="font-semibold mb-2">Troubleshooting Steps:</h3>
            <ol className="list-decimal list-inside space-y-2">
              <li>
                Ensure the <code className="bg-gray-700 px-1 rounded text-cyan-300 text-xs">REACT_APP_GOOGLE_MAPS_API_KEY</code> is set correctly in your environment.
              </li>
              <li>
                In your Google Cloud Console, verify that the <strong>"Maps JavaScript API"</strong> is enabled for your project. This is a common cause for the <code className="bg-gray-700 px-1 rounded text-cyan-300 text-xs">ApiProjectMapError</code>.
              </li>
              <li>
                Check that your API key restrictions (like HTTP referrers) are correctly configured to allow requests from this application's domain.
              </li>
            </ol>
            <a 
              href="https://console.cloud.google.com/google/maps-apis/overview" 
              target="_blank" 
              rel="noopener noreferrer" 
              className="inline-block mt-4 text-cyan-400 hover:text-cyan-300 underline"
            >
              Go to Google Cloud Console
            </a>
          </div>
        </div>
      </div>
    );
  }

  return isLoaded ? (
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
  ) : (
    <div className="flex items-center justify-center h-full bg-gray-800">
      <div className="animate-spin rounded-full h-16 w-16 border-t-2 border-b-2 border-cyan-400"></div>
    </div>
  );
};

export default Map;