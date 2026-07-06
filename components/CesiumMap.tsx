import React, { useRef, useEffect } from 'react';
import * as Cesium from 'cesium';
import 'cesium/Build/Cesium/Widgets/widgets.css';
import type { LatLngLiteral } from '../types';

// Set the Cesium Ion access token
Cesium.Ion.defaultAccessToken = process.env.CESIUM_ION_TOKEN || '';

interface CesiumMapProps {
  onMapClick: (coords: LatLngLiteral) => void;
  markerPosition: LatLngLiteral | null;
}

// Alberta center coordinates
const ALBERTA_CENTER = {
  lng: -115.0,
  lat: 55.0
};

const CesiumMap: React.FC<CesiumMapProps> = ({ onMapClick, markerPosition }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<Cesium.Viewer | null>(null);
  const markerEntityRef = useRef<Cesium.Entity | null>(null);

  // Initialize viewer
  useEffect(() => {
    if (!containerRef.current || viewerRef.current) return;

    const viewer = new Cesium.Viewer(containerRef.current, {
      terrain: Cesium.Terrain.fromWorldTerrain(),
      timeline: false,
      animation: false,
      homeButton: false,
      geocoder: false,
      sceneModePicker: true,
      baseLayerPicker: true,
      navigationHelpButton: false,
      fullscreenButton: false,
      infoBox: false,
      selectionIndicator: false,
      baseLayer: new Cesium.ImageryLayer(
        new Cesium.OpenStreetMapImageryProvider({
          url: 'https://a.tile.openstreetmap.org/'
        })
      )
    });

    // Set initial camera position over Alberta
    viewer.camera.flyTo({
      destination: Cesium.Cartesian3.fromDegrees(ALBERTA_CENTER.lng, ALBERTA_CENTER.lat, 1500000),
      duration: 0
    });

    viewerRef.current = viewer;

    return () => {
      if (viewerRef.current && !viewerRef.current.isDestroyed()) {
        viewerRef.current.destroy();
        viewerRef.current = null;
      }
    };
  }, []);

  // Set up click handler
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;

    const handler = new Cesium.ScreenSpaceEventHandler(viewer.scene.canvas);

    handler.setInputAction((click: any) => {
      const ray = viewer.camera.getPickRay(click.position);
      if (ray) {
        const cartesian = viewer.scene.globe.pick(ray, viewer.scene);
        if (Cesium.defined(cartesian)) {
          const cartographic = Cesium.Cartographic.fromCartesian(cartesian);
          const lat = Cesium.Math.toDegrees(cartographic.latitude);
          const lng = Cesium.Math.toDegrees(cartographic.longitude);
          onMapClick({ lat, lng });
        }
      }
    }, Cesium.ScreenSpaceEventType.LEFT_CLICK);

    return () => {
      handler.destroy();
    };
  }, [onMapClick]);

  // Update marker when position changes
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;

    // Remove existing marker
    if (markerEntityRef.current) {
      viewer.entities.remove(markerEntityRef.current);
      markerEntityRef.current = null;
    }

    if (markerPosition) {
      // Add new marker
      markerEntityRef.current = viewer.entities.add({
        position: Cesium.Cartesian3.fromDegrees(markerPosition.lng, markerPosition.lat, 100),
        point: {
          pixelSize: 15,
          color: Cesium.Color.CYAN,
          outlineColor: Cesium.Color.WHITE,
          outlineWidth: 2,
          heightReference: Cesium.HeightReference.CLAMP_TO_GROUND
        },
        label: {
          text: `${markerPosition.lat.toFixed(4)}°, ${markerPosition.lng.toFixed(4)}°`,
          font: '14px sans-serif',
          fillColor: Cesium.Color.WHITE,
          outlineColor: Cesium.Color.BLACK,
          outlineWidth: 2,
          style: Cesium.LabelStyle.FILL_AND_OUTLINE,
          verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
          pixelOffset: new Cesium.Cartesian2(0, -20),
          heightReference: Cesium.HeightReference.CLAMP_TO_GROUND
        }
      });

      // Fly to marker
      viewer.camera.flyTo({
        destination: Cesium.Cartesian3.fromDegrees(
          markerPosition.lng,
          markerPosition.lat,
          50000
        ),
        duration: 1.5
      });
    }
  }, [markerPosition]);

  return (
    <div
      ref={containerRef}
      style={{ width: '100%', height: '100%' }}
    />
  );
};

export default CesiumMap;
