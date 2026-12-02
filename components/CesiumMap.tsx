import React, { useRef, useEffect, useState } from 'react';
import * as Cesium from 'cesium';
import 'cesium/Build/Cesium/Widgets/widgets.css';
import type { DrapeConfig, LatLngLiteral, PresetItem } from '../types';
import {
  artifactUrl,
  fetchProjectsGeoJson,
  geocodeQuery,
  type GeocodeHit,
} from '../services/lidarService';

Cesium.Ion.defaultAccessToken = process.env.CESIUM_ION_TOKEN || '';

interface CesiumMapProps {
  onMapClick: (coords: LatLngLiteral) => void;
  onSelectPreset: (preset: PresetItem) => void;
  onUploadGeoJson: (geojson: any, label: string) => void;
  markerPosition: LatLngLiteral | null;
  halfSizeM: number;
  activeAoiGeoJson: any | null;
  drapeConfig: DrapeConfig | null;
  onChangeDrape: (cfg: DrapeConfig | null) => void;
  presets: PresetItem[];
}

const ALBERTA_CENTER = { lng: -114.8, lat: 52.2 };

const CesiumMap: React.FC<CesiumMapProps> = ({
  onMapClick,
  onSelectPreset,
  onUploadGeoJson,
  markerPosition,
  halfSizeM,
  activeAoiGeoJson,
  drapeConfig,
  onChangeDrape,
  presets,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<Cesium.Viewer | null>(null);
  const markerEntityRef = useRef<Cesium.Entity | null>(null);
  const boxEntityRef = useRef<Cesium.Entity | null>(null);
  const aoiDataSourceRef = useRef<Cesium.GeoJsonDataSource | null>(null);
  const coverageDataSourceRef = useRef<Cesium.GeoJsonDataSource | null>(null);
  const drapeLayerRef = useRef<Cesium.ImageryLayer | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [searchText, setSearchText] = useState('');
  const [searchHits, setSearchHits] = useState<GeocodeHit[]>([]);
  const [searching, setSearching] = useState(false);
  const [showCoverage, setShowCoverage] = useState(false);
  const [loadingCoverage, setLoadingCoverage] = useState(false);

  // Initialize Cesium Viewer
  useEffect(() => {
    if (!containerRef.current || viewerRef.current) return;

    const viewer = new Cesium.Viewer(containerRef.current, {
      terrain: process.env.CESIUM_ION_TOKEN ? Cesium.Terrain.fromWorldTerrain() : undefined,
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
        new Cesium.UrlTemplateImageryProvider({
          url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
          credit: 'Esri, Maxar, Earthstar Geographics',
        })
      ),
    });

    viewer.camera.flyTo({
      destination: Cesium.Cartesian3.fromDegrees(ALBERTA_CENTER.lng, ALBERTA_CENTER.lat, 950_000),
      duration: 0,
    });

    viewerRef.current = viewer;

    return () => {
      if (viewerRef.current && !viewerRef.current.isDestroyed()) {
        viewerRef.current.destroy();
        viewerRef.current = null;
      }
    };
  }, []);

  // Click handler on 3D globe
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

  // Marker + Analysis Window Box
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;

    if (markerEntityRef.current) {
      viewer.entities.remove(markerEntityRef.current);
      markerEntityRef.current = null;
    }
    if (boxEntityRef.current) {
      viewer.entities.remove(boxEntityRef.current);
      boxEntityRef.current = null;
    }

    if (markerPosition) {
      const dLat = halfSizeM / 111_320;
      const dLon = halfSizeM / (111_320 * Math.max(0.2, Math.cos((markerPosition.lat * Math.PI) / 180)));

      markerEntityRef.current = viewer.entities.add({
        position: Cesium.Cartesian3.fromDegrees(markerPosition.lng, markerPosition.lat, 40),
        point: {
          pixelSize: 13,
          color: Cesium.Color.fromCssColorString('#00e5ff'),
          outlineColor: Cesium.Color.fromCssColorString('#0d1117'),
          outlineWidth: 2.5,
          heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
          disableDepthTestDistance: Number.POSITIVE_INFINITY,
        },
        label: {
          text: `${markerPosition.lat.toFixed(4)}°, ${markerPosition.lng.toFixed(4)}°`,
          font: '600 13px sans-serif',
          fillColor: Cesium.Color.WHITE,
          outlineColor: Cesium.Color.BLACK,
          outlineWidth: 3,
          style: Cesium.LabelStyle.FILL_AND_OUTLINE,
          verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
          pixelOffset: new Cesium.Cartesian2(0, -16),
          heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
          disableDepthTestDistance: Number.POSITIVE_INFINITY,
        },
      });

      boxEntityRef.current = viewer.entities.add({
        rectangle: {
          coordinates: Cesium.Rectangle.fromDegrees(
            markerPosition.lng - dLon,
            markerPosition.lat - dLat,
            markerPosition.lng + dLon,
            markerPosition.lat + dLat
          ),
          material: Cesium.Color.fromCssColorString('#00e5ff').withAlpha(0.08),
          outline: true,
          outlineColor: Cesium.Color.fromCssColorString('#00e5ff'),
          heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
        },
      });

      const camAlt = Math.max(2200, Math.min(85_000, halfSizeM * 5.2));
      viewer.camera.flyTo({
        destination: Cesium.Cartesian3.fromDegrees(markerPosition.lng, markerPosition.lat - dLat * 0.5, camAlt),
        orientation: {
          heading: 0,
          pitch: Cesium.Math.toRadians(-68),
          roll: 0,
        },
        duration: 1.25,
      });
    }
  }, [markerPosition, halfSizeM]);

  // Custom GeoJSON AOI Polygon (e.g. Ghost Planning Envelope)
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;
    let cancelled = false;

    if (aoiDataSourceRef.current) {
      viewer.dataSources.remove(aoiDataSourceRef.current, true);
      aoiDataSourceRef.current = null;
    }

    if (activeAoiGeoJson) {
      Cesium.GeoJsonDataSource.load(activeAoiGeoJson, {
        stroke: Cesium.Color.fromCssColorString('#ffd166'),
        strokeWidth: 3,
        fill: Cesium.Color.fromCssColorString('#ffd166').withAlpha(0.14),
        clampToGround: true,
      }).then((ds) => {
        if (cancelled || !viewerRef.current) return;
        viewer.dataSources.add(ds);
        aoiDataSourceRef.current = ds;
      });
    }

    return () => {
      cancelled = true;
    };
  }, [activeAoiGeoJson]);

  // Toggleable Alberta LiDAR Project Footprints Layer (114 flights)
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;

    if (!showCoverage) {
      if (coverageDataSourceRef.current) {
        coverageDataSourceRef.current.show = false;
      }
      return;
    }

    if (coverageDataSourceRef.current) {
      coverageDataSourceRef.current.show = true;
      return;
    }

    let cancelled = false;
    setLoadingCoverage(true);
    fetchProjectsGeoJson()
      .then((gj) => {
        if (!gj || cancelled || !viewerRef.current) return;
        return Cesium.GeoJsonDataSource.load(gj, { clampToGround: true });
      })
      .then((ds) => {
        if (!ds || cancelled || !viewerRef.current) return;
        for (const entity of ds.entities.values) {
          if (entity.polygon) {
            const dens = entity.properties?.density?.getValue() || 0;
            const col =
              dens >= 50
                ? Cesium.Color.fromCssColorString('#00e5ff')
                : dens >= 15
                ? Cesium.Color.fromCssColorString('#2dd4bf')
                : Cesium.Color.fromCssColorString('#ffd166');
            entity.polygon.material = new Cesium.ColorMaterialProperty(col.withAlpha(0.22));
            entity.polygon.outline = new Cesium.ConstantProperty(true);
            entity.polygon.outlineColor = new Cesium.ConstantProperty(col.withAlpha(0.75));
          }
        }
        viewerRef.current.dataSources.add(ds);
        coverageDataSourceRef.current = ds;
      })
      .finally(() => {
        if (!cancelled) setLoadingCoverage(false);
      });

    return () => {
      cancelled = true;
    };
  }, [showCoverage]);

  // Live Rendered LiDAR LRM / Landform Drape on 3D Globe
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;
    let cancelled = false;

    if (drapeLayerRef.current) {
      viewer.imageryLayers.remove(drapeLayerRef.current, true);
      drapeLayerRef.current = null;
    }

    if (!drapeConfig) return;

    const [west, south, east, north] = drapeConfig.bounds;
    Cesium.SingleTileImageryProvider.fromUrl(drapeConfig.url, {
      rectangle: Cesium.Rectangle.fromDegrees(west, south, east, north),
    })
      .then((provider) => {
        if (cancelled || !viewerRef.current) return;
        const layer = viewerRef.current.imageryLayers.addImageryProvider(provider);
        layer.alpha = drapeConfig.opacity;
        drapeLayerRef.current = layer;
      })
      .catch((err) => {
        console.warn('Failed to load globe drape overlay:', err);
      });

    return () => {
      cancelled = true;
    };
  }, [drapeConfig?.url, drapeConfig?.bounds?.[0], drapeConfig?.bounds?.[1], drapeConfig?.bounds?.[2], drapeConfig?.bounds?.[3]]);

  useEffect(() => {
    if (drapeLayerRef.current && drapeConfig) {
      drapeLayerRef.current.alpha = drapeConfig.opacity;
    }
  }, [drapeConfig?.opacity]);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchText.trim()) return;
    setSearching(true);
    try {
      const hits = await geocodeQuery(searchText);
      setSearchHits(hits);
      if (hits.length === 1) {
        onMapClick({ lat: hits[0].lat, lng: hits[0].lon });
        setSearchHits([]);
      }
    } finally {
      setSearching(false);
    }
  };

  const handleFileChange = (file: File) => {
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const parsed = JSON.parse(String(reader.result));
        onUploadGeoJson(parsed, file.name.replace(/\.(geo)?json$/i, ''));
      } catch {
        alert('Invalid GeoJSON file');
      }
    };
    reader.readAsText(file);
  };

  return (
    <div
      className="relative w-full h-full select-none"
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        const f = e.dataTransfer.files?.[0];
        if (f) handleFileChange(f);
      }}
    >
      <div ref={containerRef} style={{ width: '100%', height: '100%' }} />

      {/* Top Floating Search + Layer Controls */}
      <div className="absolute top-3 left-3 right-3 md:right-36 z-20 flex flex-col gap-2 pointer-events-none">
        <div className="flex flex-wrap items-center gap-2 pointer-events-auto">
          <form onSubmit={handleSearch} className="relative flex-grow max-w-md">
            <input
              type="text"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              placeholder="Search place, lat/lon (51.28, -115.14), site, or Borden (EePf)..."
              className="w-full bg-[#0d1117]/90 backdrop-blur text-gray-100 placeholder-gray-400 text-xs sm:text-sm px-3.5 py-2 pr-16 rounded-lg border border-gray-700 focus:border-cyan-400 focus:outline-none shadow-xl"
            />
            <button
              type="submit"
              disabled={searching}
              className="absolute right-1.5 top-1.5 px-2.5 py-1 rounded bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-medium"
            >
              {searching ? '...' : 'Go'}
            </button>

            {searchHits.length > 0 && (
              <div className="absolute left-0 right-0 mt-1 bg-[#0d1117]/95 backdrop-blur border border-gray-700 rounded-lg shadow-2xl overflow-hidden z-30">
                {searchHits.map((h, i) => (
                  <button
                    key={`${h.name}-${i}`}
                    type="button"
                    onClick={() => {
                      onMapClick({ lat: h.lat, lng: h.lon });
                      setSearchHits([]);
                    }}
                    className="w-full px-3 py-2 text-left text-xs hover:bg-gray-800 flex items-center justify-between border-b border-gray-800/70 last:border-0"
                  >
                    <span className="text-gray-100 font-medium truncate">{h.name}</span>
                    <span className="text-cyan-400 font-mono ml-2 shrink-0">{h.kind}</span>
                  </button>
                ))}
              </div>
            )}
          </form>

          <button
            type="button"
            onClick={() => setShowCoverage((v) => !v)}
            className={`px-3 py-2 rounded-lg text-xs font-medium border shadow-lg backdrop-blur transition-colors ${
              showCoverage
                ? 'bg-cyan-600/90 border-cyan-400 text-white'
                : 'bg-[#0d1117]/90 border-gray-700 text-gray-200 hover:border-cyan-500/60'
            }`}
          >
            {loadingCoverage ? 'Loading Polygons…' : showCoverage ? '✓ AB LiDAR Coverage ON' : 'Show AB LiDAR Polygons'}
          </button>

          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="px-3 py-2 rounded-lg text-xs font-medium bg-[#0d1117]/90 hover:bg-gray-800 border border-amber-500/40 text-amber-300 shadow-lg backdrop-blur"
            title="Upload or drag-and-drop any GeoJSON polygon AOI"
          >
            + GeoJSON AOI
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept=".geojson,.json"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) handleFileChange(f);
              e.target.value = '';
            }}
          />
        </div>

        {/* Quick-Jump Presets Bar */}
        {presets.length > 0 && (
          <div className="flex items-center gap-1.5 overflow-x-auto pb-1 pointer-events-auto max-w-full">
            <span className="text-[11px] text-gray-400 bg-[#0d1117]/80 px-2 py-0.5 rounded shrink-0">
              Jump:
            </span>
            {presets.slice(0, 7).map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => onSelectPreset(p)}
                title={p.subtitle}
                className={`px-2.5 py-1 rounded-full text-[11px] font-medium shrink-0 border backdrop-blur transition-colors ${
                  p.id.startsWith('ghost')
                    ? 'bg-amber-950/80 hover:bg-amber-900/90 border-amber-500/50 text-amber-200'
                    : 'bg-[#0d1117]/85 hover:bg-gray-800 border-gray-700 text-cyan-200'
                }`}
              >
                {p.name.replace(/\s*\(.*?\)\s*/g, '')}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Bottom-left Live Globe Drape HUD */}
      {drapeConfig && (
        <div className="absolute bottom-6 left-3 z-20 bg-[#0d1117]/92 backdrop-blur border border-cyan-500/50 rounded-xl p-3 shadow-2xl text-xs space-y-2 max-w-xs">
          <div className="flex items-center justify-between gap-3">
            <span className="font-semibold text-cyan-300">3D Globe LiDAR Drape</span>
            <button
              onClick={() => onChangeDrape(null)}
              className="text-gray-400 hover:text-white px-1.5 py-0.5 rounded bg-gray-800"
            >
              Hide
            </button>
          </div>
          <div className="flex gap-1.5">
            <button
              onClick={() =>
                onChangeDrape({
                  ...drapeConfig,
                  layer: 'lrm_hillshade',
                  url: artifactUrl(drapeConfig.slug, 'drape_lrm_hillshade.png', Date.now()),
                })
              }
              className={`flex-1 py-1 px-2 rounded border ${
                drapeConfig.layer === 'lrm_hillshade'
                  ? 'bg-cyan-600 border-cyan-400 text-white'
                  : 'bg-gray-800 border-gray-700 text-gray-300'
              }`}
            >
              LRM + Hillshade
            </button>
            <button
              onClick={() =>
                onChangeDrape({
                  ...drapeConfig,
                  layer: 'landforms',
                  url: artifactUrl(drapeConfig.slug, 'drape_landforms.png', Date.now()),
                })
              }
              className={`flex-1 py-1 px-2 rounded border ${
                drapeConfig.layer === 'landforms'
                  ? 'bg-cyan-600 border-cyan-400 text-white'
                  : 'bg-gray-800 border-gray-700 text-gray-300'
              }`}
            >
              Creeks &amp; Ridges
            </button>
          </div>
          <div className="flex items-center gap-2 text-gray-300">
            <span>Opacity</span>
            <input
              type="range"
              min="0.15"
              max="1"
              step="0.05"
              value={drapeConfig.opacity}
              onChange={(e) => onChangeDrape({ ...drapeConfig, opacity: parseFloat(e.target.value) })}
              className="flex-grow accent-cyan-400"
            />
            <span className="font-mono w-9 text-right">{Math.round(drapeConfig.opacity * 100)}%</span>
          </div>
        </div>
      )}
    </div>
  );
};

export default CesiumMap;
