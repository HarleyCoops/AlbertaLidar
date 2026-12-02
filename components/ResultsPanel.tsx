import React, { useEffect, useState } from 'react';
import type { DrapeConfig, LatLngLiteral, PresetItem } from '../types';
import {
  artifactUrl,
  buildEarthUrl,
  exploreLocation,
  fetchSilo,
  fetchSilos,
  fetchWeb3D,
  rerunDetector,
  type LidarSearchResult,
  type LidarTile,
  type SiloMeta,
  type SiloRecord,
  type Web3DPayload,
} from '../services/lidarService';
import Terrain3DViewer from './Terrain3DViewer';
import { DownloadIcon, ExclamationIcon, LocationMarkerIcon } from './icons';

interface ResultsPanelProps {
  isLoading: boolean;
  error: string | null;
  data: LidarSearchResult | null;
  selectedLocation: LatLngLiteral | null;
  halfSizeM: number;
  onChangeHalfSizeM: (v: number) => void;
  activeAoiGeoJson: any | null;
  activeAoiLabel: string | null;
  onClearAoi: () => void;
  onJumpToCoords: (coords: LatLngLiteral, halfSize?: number) => void;
  drapeConfig: DrapeConfig | null;
  onChangeDrape: (cfg: DrapeConfig | null) => void;
  presets: PresetItem[];
  onSelectPreset: (p: PresetItem) => void;
}

const STAGE_LABELS: Record<string, string> = {
  queued: 'Queued pipeline job…',
  audit: '1/5 Auditing multi-source LiDAR & STAC COGs…',
  acquire: '2/5 Streaming COPC octree / bare-earth elevation…',
  render: '3/5 Computing multishade, LRM & landform fusion…',
  '3d_and_ply': '4/5 Building 3D point splats, PLY & globe drapes…',
  detect: '5/5 Running pit, compound & ring geometry detector…',
};

const DownloadChip: React.FC<{ label: string; url: string; primary?: boolean }> = ({
  label,
  url,
  primary = false,
}) => {
  if (!url) return null;
  const filename = url.split('?')[0].split('/').pop() || 'artifact';
  return (
    <a
      href={url}
      download={filename}
      target="_blank"
      rel="noopener noreferrer"
      className={`inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
        primary
          ? 'bg-cyan-600 hover:bg-cyan-500 text-white'
          : 'bg-gray-800 hover:bg-gray-700 text-gray-200 border border-gray-700'
      }`}
    >
      <DownloadIcon className="w-3.5 h-3.5" />
      {label}
    </a>
  );
};

const HrdemTileCard: React.FC<{ tile: LidarTile }> = ({ tile }) => {
  const [open, setOpen] = useState(false);
  const years =
    tile.yearMax && tile.yearMax !== tile.yearMin ? `${tile.yearMin}–${tile.yearMax}` : tile.yearMin;
  return (
    <div className="border border-gray-700/80 rounded-lg overflow-hidden bg-gray-900/40">
      <button
        onClick={() => setOpen(!open)}
        className="w-full px-3 py-2.5 text-left flex items-center justify-between hover:bg-gray-800/60"
      >
        <div className="truncate pr-2">
          <div className="text-xs font-semibold text-cyan-300 truncate">{tile.tileName}</div>
          <div className="text-[11px] text-gray-400">
            {tile.projectName} &bull; {years} &bull; {tile.resolution} &bull; {tile.tileAreaSqKm.toFixed(1)} km²
          </div>
        </div>
        <span className="text-gray-400 text-sm">{open ? '−' : '+'}</span>
      </button>
      {open && (
        <div className="p-3 border-t border-gray-800 space-y-2 bg-gray-950/40">
          <div className="flex flex-wrap gap-1.5">
            <DownloadChip label="DTM GeoTIFF" url={tile.dtmUrl} primary />
            <DownloadChip label="DSM GeoTIFF" url={tile.dsmUrl} />
            <DownloadChip label="Hillshade" url={tile.hillshadeUrl} />
            <DownloadChip label="Slope" url={tile.slopeUrl} />
          </div>
        </div>
      )}
    </div>
  );
};

const ResultsPanel: React.FC<ResultsPanelProps> = ({
  isLoading,
  error,
  data,
  selectedLocation,
  halfSizeM,
  onChangeHalfSizeM,
  activeAoiGeoJson,
  activeAoiLabel,
  onClearAoi,
  onJumpToCoords,
  drapeConfig,
  onChangeDrape,
  presets,
  onSelectPreset,
}) => {
  const [customName, setCustomName] = useState('');
  const [preferTier, setPreferTier] = useState('auto');
  const [exploring, setExploring] = useState(false);
  const [exploreStage, setExploreStage] = useState<string>('');
  const [exploreError, setExploreError] = useState<string | null>(null);

  const [activeSilo, setActiveSilo] = useState<SiloRecord | null>(null);
  const [artifactStamp, setArtifactStamp] = useState<number>(() => Date.now());
  const [activeTab, setActiveTab] = useState<
    'dtm' | 'lrm' | 'fusion' | 'oblique' | 'detect' | '3d'
  >('dtm');
  const [web3d, setWeb3d] = useState<Web3DPayload | null>(null);
  const [lightboxUrl, setLightboxUrl] = useState<string | null>(null);

  const [siloLibrary, setSiloLibrary] = useState<Array<{ slug: string; silo: SiloMeta }>>([]);
  const [pitDepth, setPitDepth] = useState(0.14);
  const [detecting, setDetecting] = useState(false);
  const [customHits, setCustomHits] = useState<any[] | null>(null);

  // Refresh built silo library on mount & after renders
  const refreshLibrary = () => {
    fetchSilos().then((items) => setSiloLibrary(items));
  };

  useEffect(() => {
    refreshLibrary();
  }, []);

  // Auto-load matching prebuilt silo if user clicks near an already-rendered site/preset
  useEffect(() => {
    setExploreError(null);
    setCustomHits(null);
    if (!selectedLocation || siloLibrary.length === 0) return;

    const match = siloLibrary.find((item) => {
      const dLat = Math.abs((item.silo.lat ?? 0) - selectedLocation.lat);
      const dLon = Math.abs((item.silo.lon ?? 0) - selectedLocation.lng);
      return dLat < 0.004 && dLon < 0.004;
    });
    if (match) {
      fetchSilo(match.slug).then((rec) => {
        if (rec) {
          setActiveSilo(rec);
          setArtifactStamp(Date.now());
          if (rec.artifacts.includes('terrain_web3d.json')) {
            fetchWeb3D(rec.slug).then(setWeb3d);
          } else {
            setWeb3d(null);
          }
        }
      });
    } else {
      setActiveSilo(null);
      setWeb3d(null);
    }
  }, [selectedLocation?.lat, selectedLocation?.lng, siloLibrary.length]);

  const handleRunExplore = async () => {
    if (!selectedLocation) return;
    setExploring(true);
    setExploreStage('queued');
    setExploreError(null);
    setCustomHits(null);
    try {
      const label =
        customName.trim() ||
        activeAoiLabel ||
        `Alberta_${selectedLocation.lat.toFixed(4)}_${selectedLocation.lng.toFixed(4)}`;
      const rec = await exploreLocation(
        {
          lat: selectedLocation.lat,
          lon: selectedLocation.lng,
          halfSizeM,
          name: label,
          preferTier,
          geojsonAoi: activeAoiGeoJson,
        },
        (st) => setExploreStage(st)
      );
      const ts = Date.now();
      setActiveSilo(rec);
      setArtifactStamp(ts);
      setActiveTab('dtm');
      refreshLibrary();

      if (rec.artifacts.includes('terrain_web3d.json')) {
        fetchWeb3D(rec.slug, ts).then(setWeb3d);
      }
      // Automatically drape newly rendered LRM + Hillshade onto the 3D globe!
      const bounds = rec.silo.drape_overlays?.wgs84_bounds || rec.silo.wgs84_bounds;
      if (bounds && rec.artifacts.includes('drape_lrm_hillshade.png')) {
        onChangeDrape({
          slug: rec.slug,
          layer: 'lrm_hillshade',
          opacity: 0.85,
          bounds,
          url: artifactUrl(rec.slug, 'drape_lrm_hillshade.png', ts),
        });
      }
    } catch (err) {
      setExploreError(err instanceof Error ? err.message : 'Failed to render location');
    } finally {
      setExploring(false);
      setExploreStage('');
    }
  };

  const handleLoadLibrarySilo = async (slug: string) => {
    const rec = await fetchSilo(slug);
    if (!rec) return;
    const ts = Date.now();
    setActiveSilo(rec);
    setArtifactStamp(ts);
    setCustomHits(null);
    onJumpToCoords({ lat: rec.silo.lat, lng: rec.silo.lon }, rec.silo.half_size_m || 400);
    if (rec.artifacts.includes('terrain_web3d.json')) {
      fetchWeb3D(rec.slug, ts).then(setWeb3d);
    } else {
      setWeb3d(null);
    }
    const bounds = rec.silo.drape_overlays?.wgs84_bounds || rec.silo.wgs84_bounds;
    if (bounds && rec.artifacts.includes('drape_lrm_hillshade.png')) {
      onChangeDrape({
        slug: rec.slug,
        layer: 'lrm_hillshade',
        opacity: 0.85,
        bounds,
        url: artifactUrl(rec.slug, 'drape_lrm_hillshade.png', ts),
      });
    }
  };

  const handleRetuneDetector = async () => {
    if (!activeSilo) return;
    setDetecting(true);
    try {
      const res = await rerunDetector(activeSilo.slug, pitDepth, 0.8, 45.0);
      setCustomHits(res.detections || []);
    } catch (err) {
      setExploreError(err instanceof Error ? err.message : 'Detector re-run failed');
    } finally {
      setDetecting(false);
    }
  };

  const audit = data?.audit;
  const verdictMeta = {
    COVERED_POINTCLOUD: {
      badge: 'TIER 1 • COPC POINT CLOUD',
      cls: 'bg-cyan-950/70 border-cyan-500/60 text-cyan-200',
    },
    PARTIAL_POINTCLOUD: {
      badge: 'TIER 1 • PARTIAL COPC COVERAGE',
      cls: 'bg-teal-950/70 border-teal-500/60 text-teal-200',
    },
    COVERED_HRDEM_RASTER: {
      badge: 'TIER 2 • HRDEM 1m BARE-EARTH',
      cls: 'bg-emerald-950/70 border-emerald-500/60 text-emerald-200',
    },
    LIDAR_GAP_REGIONAL_DEM: {
      badge: 'TIER 3 • LIDAR GAP (30m MRDEM FALLBACK)',
      cls: 'bg-amber-950/70 border-amber-500/60 text-amber-200',
    },
  }[audit?.verdict || 'LIDAR_GAP_REGIONAL_DEM'];

  const plyFile = activeSilo?.artifacts.find((a) => a.endsWith('.ply'));

  return (
    <div className="p-4 sm:p-5 h-full flex flex-col bg-[#0d1117] text-gray-200">
      {/* Header */}
      <header className="pb-3 border-b border-gray-800 flex items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight">
            Alberta<span className="text-cyan-400">LiDAR</span> Explorer
          </h1>
          <p className="text-xs text-gray-400">
            Universal COPC Point-Cloud + HRDEM + Regional Terrain Studio
          </p>
        </div>
        <span
          className={`px-2 py-0.5 rounded-full text-[10px] font-mono border ${
            data?.backendOnline !== false
              ? 'bg-emerald-950/60 border-emerald-600/50 text-emerald-300'
              : 'bg-gray-800 border-gray-700 text-gray-400'
          }`}
        >
          {data?.backendOnline ? 'Engine Online' : 'Live REST Mode'}
        </span>
      </header>

      <div className="flex-grow overflow-y-auto py-4 space-y-4 pr-1">
        {/* Active GeoJSON AOI Banner */}
        {activeAoiGeoJson && (
          <div className="p-2.5 rounded-lg bg-amber-950/40 border border-amber-500/40 flex items-center justify-between text-xs">
            <div className="truncate">
              <span className="text-amber-300 font-semibold">AOI Polygon: </span>
              <span className="text-amber-100">{activeAoiLabel || 'Custom GeoJSON'}</span>
            </div>
            <button
              onClick={onClearAoi}
              className="ml-2 px-2 py-0.5 rounded bg-gray-800 hover:bg-gray-700 text-gray-300 shrink-0"
            >
              Clear
            </button>
          </div>
        )}

        {/* Initial Empty State */}
        {!selectedLocation && !isLoading && (
          <div className="space-y-4">
            <div className="text-center p-5 rounded-xl bg-gray-900/50 border border-gray-800 space-y-3">
              <LocationMarkerIcon className="w-12 h-12 mx-auto text-cyan-400" />
              <h2 className="text-lg font-bold text-white">Explore &amp; Render Any Location</h2>
              <p className="text-xs text-gray-400 leading-relaxed">
                Click anywhere on the 3D globe, search a place or coordinate, or drop a GeoJSON
                AOI. The pipeline audits CanElevation COPC point clouds, HRDEM 1m COGs, and
                MRDEM-30 bare-earth terrain, then renders LRM hillshades, 3D clouds, and globe
                drapes on demand.
              </p>
            </div>

            {presets.length > 0 && (
              <div className="space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-400">
                  Featured Test Areas &amp; Archaeological Sites
                </h3>
                <div className="space-y-1.5">
                  {presets.map((p) => (
                    <button
                      key={p.id}
                      onClick={() => onSelectPreset(p)}
                      className="w-full p-2.5 rounded-lg bg-gray-900/60 hover:bg-gray-800/80 border border-gray-800 hover:border-cyan-500/40 text-left transition-colors"
                    >
                      <div className="text-xs font-semibold text-cyan-300">{p.name}</div>
                      <div className="text-[11px] text-gray-400 truncate">{p.subtitle}</div>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Loading Audit */}
        {isLoading && (
          <div className="py-10 flex flex-col items-center justify-center text-center space-y-3">
            <div className="animate-spin rounded-full h-11 w-11 border-b-2 border-cyan-400"></div>
            <p className="text-sm text-gray-300">Auditing Multi-Source LiDAR Coverage…</p>
            <p className="text-xs text-gray-500">
              Checking CanElevation COPC polygons, 375-byte LAS headers &amp; NRCan STAC COGs
            </p>
          </div>
        )}

        {/* Error */}
        {!isLoading && error && (
          <div className="p-3 border border-red-500/40 bg-red-950/30 rounded-lg text-xs text-red-200 flex items-start gap-2">
            <ExclamationIcon className="w-5 h-5 text-red-400 shrink-0" />
            <div>{error}</div>
          </div>
        )}

        {/* Location Audit + Render Controls */}
        {!isLoading && selectedLocation && data && (
          <div className="space-y-4">
            {/* Coordinate & Coverage Audit Card */}
            <div className="p-3.5 rounded-xl bg-gray-900/60 border border-gray-800 space-y-2.5">
              <div className="flex items-center justify-between gap-2 flex-wrap">
                <span className={`px-2.5 py-0.5 rounded-md text-[11px] font-bold border ${verdictMeta.cls}`}>
                  {verdictMeta.badge}
                </span>
                {audit?.borden?.code && (
                  <span className="font-mono text-xs px-2 py-0.5 rounded bg-gray-800 text-amber-300 border border-gray-700">
                    Borden {audit.borden.code}
                  </span>
                )}
              </div>

              <div className="flex items-center justify-between text-xs text-gray-300 font-mono">
                <span>
                  {selectedLocation.lat.toFixed(5)}° N, {Math.abs(selectedLocation.lng).toFixed(5)}° W
                </span>
                <a
                  href={audit?.google_earth_url || buildEarthUrl(selectedLocation.lat, selectedLocation.lng)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-cyan-400 hover:text-cyan-300 font-sans"
                >
                  🌍 Google Earth ↗
                </a>
              </div>

              {audit && audit.canelevation_copc.tile_count > 0 && (
                <div className="text-xs text-gray-300 bg-cyan-950/25 border border-cyan-800/40 rounded-lg p-2.5 space-y-1">
                  <div className="font-semibold text-cyan-300">
                    {audit.canelevation_copc.tile_count} COPC Point-Cloud Tile
                    {audit.canelevation_copc.tile_count !== 1 ? 's' : ''} Intersecting Window (
                    {Math.round(audit.canelevation_copc.window_coverage_fraction * 100)}% covered)
                  </div>
                  <div className="text-[11px] text-gray-300">
                    Projects: <span className="text-white">{audit.canelevation_copc.projects.join(', ')}</span>
                    {audit.canelevation_copc.max_density_pts_m2 != null && (
                      <>
                        {' '}
                        &bull; Peak{' '}
                        <span className="text-cyan-300 font-mono">
                          {audit.canelevation_copc.max_density_pts_m2} pts/m²
                        </span>
                      </>
                    )}
                  </div>
                </div>
              )}

              {audit?.canelevation_copc.nearest_tile && audit.canelevation_copc.window_coverage_fraction < 0.99 && (
                <div className="text-xs bg-amber-950/25 border border-amber-700/40 rounded-lg p-2.5 flex items-center justify-between gap-2">
                  <div>
                    <div className="text-amber-200 font-medium">
                      Nearest COPC LiDAR: {audit.canelevation_copc.nearest_tile.distance_km} km{' '}
                      {audit.canelevation_copc.nearest_tile.direction}
                    </div>
                    <div className="text-[11px] text-gray-400">
                      {audit.canelevation_copc.nearest_tile.project} (
                      {audit.canelevation_copc.nearest_tile.density_pts_m2 ?? '?'} pts/m²)
                    </div>
                  </div>
                  <button
                    onClick={() =>
                      onJumpToCoords(
                        {
                          lat: audit.canelevation_copc.nearest_tile!.centroid_lat,
                          lng: audit.canelevation_copc.nearest_tile!.centroid_lon,
                        },
                        450
                      )
                    }
                    className="px-2.5 py-1.5 rounded bg-amber-600/80 hover:bg-amber-500 text-white text-[11px] font-semibold shrink-0"
                  >
                    Jump to Tile →
                  </button>
                </div>
              )}
            </div>

            {/* Live Render Studio Controls */}
            {data.backendOnline && (
              <div className="p-3.5 rounded-xl bg-gray-900/80 border border-cyan-500/30 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wider text-cyan-300">
                    Render &amp; Analyze Window
                  </span>
                  <span className="text-[11px] text-gray-400 font-mono">
                    {((halfSizeM * 2) / 1000).toFixed(1)} × {((halfSizeM * 2) / 1000).toFixed(1)} km
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div>
                    <label className="block text-[11px] text-gray-400 mb-1">Half-Width Radius</label>
                    <select
                      value={halfSizeM}
                      onChange={(e) => onChangeHalfSizeM(Number(e.target.value))}
                      className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-gray-100"
                    >
                      <option value={250}>250 m (500m box — site closeup)</option>
                      <option value={500}>500 m (1 km box — standard)</option>
                      <option value={1000}>1.0 km (2 km box — valley)</option>
                      <option value={2000}>2.0 km (4 km box — corridor)</option>
                      <option value={5000}>5.0 km (10 km box — regional)</option>
                      <option value={6000}>6.0 km (12 km box — Ghost AOI)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] text-gray-400 mb-1">Source Tier</label>
                    <select
                      value={preferTier}
                      onChange={(e) => setPreferTier(e.target.value)}
                      className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-gray-100"
                    >
                      <option value="auto">Auto (Best Available)</option>
                      <option value="copc_pointcloud">Tier 1: COPC Point Cloud</option>
                      <option value="hrdem_1m">Tier 2: HRDEM 1m COG</option>
                      <option value="mrdem_30m">Tier 3: MRDEM 30m Regional</option>
                    </select>
                  </div>
                </div>

                <input
                  type="text"
                  value={customName}
                  onChange={(e) => setCustomName(e.target.value)}
                  placeholder={activeAoiLabel || 'Optional label (e.g. Ghost River Crossing)...'}
                  className="w-full bg-gray-800 border border-gray-700 rounded px-2.5 py-1.5 text-xs text-gray-100 placeholder-gray-500"
                />

                <button
                  onClick={handleRunExplore}
                  disabled={exploring}
                  className="w-full py-2.5 px-4 rounded-lg bg-gradient-to-r from-cyan-600 to-teal-600 hover:from-cyan-500 hover:to-teal-500 disabled:opacity-50 text-white font-semibold text-sm shadow-lg transition-all"
                >
                  {exploring
                    ? STAGE_LABELS[exploreStage] || `Running (${exploreStage})…`
                    : '⚡ Explore & Render Location'}
                </button>

                {exploreError && (
                  <p className="text-xs text-red-300 bg-red-950/40 border border-red-800/50 rounded p-2">
                    {exploreError}
                  </p>
                )}
              </div>
            )}

            {/* Rendered Silo Output Studio */}
            {activeSilo && (
              <div className="p-3.5 rounded-xl bg-gray-900/70 border border-gray-700 space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-bold text-white">{activeSilo.silo.site}</h3>
                    <p className="text-[11px] text-gray-400">
                      {activeSilo.silo.data_product || activeSilo.silo.project}
                      {activeSilo.silo.relief_m != null && ` • Relief ${activeSilo.silo.relief_m}m`}
                      {activeSilo.silo.points > 0 &&
                        ` • ${(activeSilo.silo.points / 1e6).toFixed(2)}M pts (${activeSilo.silo.density_pts_m2} pts/m²)`}
                    </p>
                  </div>
                  {(activeSilo.silo.drape_overlays?.wgs84_bounds || activeSilo.silo.wgs84_bounds) &&
                    activeSilo.artifacts.includes('drape_lrm_hillshade.png') && (
                      <button
                        onClick={() => {
                          if (drapeConfig?.slug === activeSilo.slug) {
                            onChangeDrape(null);
                          } else {
                            const b =
                              activeSilo.silo.drape_overlays?.wgs84_bounds ||
                              activeSilo.silo.wgs84_bounds!;
                            onChangeDrape({
                              slug: activeSilo.slug,
                              layer: 'lrm_hillshade',
                              opacity: 0.85,
                              bounds: b,
                              url: artifactUrl(activeSilo.slug, 'drape_lrm_hillshade.png', artifactStamp),
                            });
                          }
                        }}
                        className={`px-2.5 py-1 rounded text-[11px] font-semibold shrink-0 border ${
                          drapeConfig?.slug === activeSilo.slug
                            ? 'bg-cyan-600 border-cyan-400 text-white'
                            : 'bg-gray-800 hover:bg-gray-700 border-cyan-500/40 text-cyan-300'
                        }`}
                      >
                        {drapeConfig?.slug === activeSilo.slug ? '✓ Draped on Globe' : 'Drape on Globe'}
                      </button>
                    )}
                </div>

                {/* Visual Stage Tabs */}
                <div className="flex flex-wrap gap-1 border-b border-gray-800 pb-2 text-[11px]">
                  {[
                    { id: 'dtm', label: 'DTM + LRM', req: 'dtm_annotated.png' },
                    { id: 'lrm', label: 'LRM X-Ray', req: 'lrm_fine.png' },
                    { id: 'fusion', label: 'Landform Fusion', req: 'landform_fusion.png' },
                    { id: 'oblique', label: '3D Oblique', req: 'oblique.png' },
                    { id: 'detect', label: `Detections (${activeSilo.silo.n_detections ?? 0})`, req: 'detections_overlay.png' },
                    ...(web3d ? [{ id: '3d', label: 'Interactive 3D', req: 'terrain_web3d.json' }] : []),
                  ]
                    .filter((t) => activeSilo.artifacts.includes(t.req))
                    .map((t) => (
                      <button
                        key={t.id}
                        onClick={() => setActiveTab(t.id as any)}
                        className={`px-2.5 py-1 rounded font-medium ${
                          activeTab === t.id
                            ? 'bg-cyan-600 text-white'
                            : 'bg-gray-800 text-gray-300 hover:bg-gray-700'
                        }`}
                      >
                        {t.label}
                      </button>
                    ))}
                </div>

                {/* Tab Content */}
                {activeTab === '3d' && web3d ? (
                  <Terrain3DViewer data={web3d} />
                ) : (
                  (() => {
                    const fileMap: Record<string, string> = {
                      dtm: 'dtm_annotated.png',
                      lrm: 'lrm_fine.png',
                      fusion: 'landform_fusion.png',
                      oblique: 'oblique.png',
                      detect: 'detections_overlay.png',
                    };
                    const fname = fileMap[activeTab] || 'dtm_annotated.png';
                    const imgUrl = artifactUrl(activeSilo.slug, fname, artifactStamp);
                    return (
                      <div className="space-y-2">
                        <img
                          src={imgUrl}
                          alt={`${activeSilo.silo.site} ${activeTab}`}
                          onClick={() => setLightboxUrl(imgUrl)}
                          className="w-full rounded-lg border border-gray-800 cursor-zoom-in hover:border-cyan-500/50 transition-colors"
                        />
                        <p className="text-[11px] text-gray-500 italic">{activeSilo.silo.caveat}</p>
                      </div>
                    );
                  })()
                )}

                {/* Interactive Detector Retuner on Detections Tab */}
                {activeTab === 'detect' && activeSilo.silo.tier !== 'mrdem_30m' && (
                  <div className="p-2.5 rounded-lg bg-gray-950/60 border border-gray-800 space-y-2 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-amber-300 font-medium">
                        Retune Pit Depth Threshold: {pitDepth.toFixed(2)} m
                      </span>
                      <button
                        onClick={handleRetuneDetector}
                        disabled={detecting}
                        className="px-2.5 py-1 rounded bg-amber-600 hover:bg-amber-500 text-white text-[11px] font-semibold"
                      >
                        {detecting ? 'Scanning…' : 'Re-run Detector'}
                      </button>
                    </div>
                    <input
                      type="range"
                      min="0.06"
                      max="0.45"
                      step="0.02"
                      value={pitDepth}
                      onChange={(e) => setPitDepth(parseFloat(e.target.value))}
                      className="w-full accent-amber-400"
                    />
                    {customHits && (
                      <div className="max-h-36 overflow-y-auto space-y-1 font-mono text-[11px] text-gray-300 pt-1">
                        <div className="text-amber-200 font-sans">
                          {customHits.length} candidate depression(s) ≥ {pitDepth.toFixed(2)} m:
                        </div>
                        {customHits.slice(0, 12).map((h, idx) => (
                          <div key={idx} className="flex justify-between border-b border-gray-800/60 py-0.5">
                            <span>
                              E{h.utm[0]} N{h.utm[1]}
                            </span>
                            <span className="text-cyan-300">
                              {h.area_m2}m² • -{h.depth_m}m {h.shape_class ? `[${h.shape_class}]` : ''}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* Export Artifacts */}
                <div className="pt-2 border-t border-gray-800 flex flex-wrap gap-1.5">
                  {plyFile && (
                    <DownloadChip
                      label="3D PLY (Blender)"
                      url={artifactUrl(activeSilo.slug, plyFile)}
                      primary
                    />
                  )}
                  {activeSilo.artifacts.includes('dem.tif') && (
                    <DownloadChip
                      label="DEM GeoTIFF (QGIS)"
                      url={artifactUrl(activeSilo.slug, 'dem.tif')}
                    />
                  )}
                  {activeSilo.artifacts.includes('slice.npz') && (
                    <DownloadChip
                      label="Raw Slice NPZ"
                      url={artifactUrl(activeSilo.slug, 'slice.npz')}
                    />
                  )}
                  {activeSilo.artifacts.includes('detections.json') && (
                    <DownloadChip
                      label="Detections JSON"
                      url={artifactUrl(activeSilo.slug, 'detections.json')}
                    />
                  )}
                </div>
              </div>
            )}

            {/* Direct NRCan HRDEM GeoTIFF Tiles */}
            {data.tiles.length > 0 && (
              <div className="space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-400">
                  NRCan HRDEM GeoTIFF Tiles ({data.tiles.length})
                </h3>
                {data.tiles.map((t, idx) => (
                  <HrdemTileCard key={t.dtmUrl || idx} tile={t} />
                ))}
              </div>
            )}

            {/* Direct COPC LAZ Tile Links */}
            {audit && audit.canelevation_copc.tiles.length > 0 && (
              <div className="space-y-1.5">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-400">
                  Raw CanElevation COPC .laz Tiles ({audit.canelevation_copc.tiles.length})
                </h3>
                <div className="max-h-40 overflow-y-auto space-y-1">
                  {audit.canelevation_copc.tiles.slice(0, 10).map((ct, i) => (
                    <div
                      key={i}
                      className="px-2.5 py-1.5 rounded bg-gray-900/50 border border-gray-800 flex items-center justify-between gap-2 text-[11px]"
                    >
                      <span className="font-mono text-gray-300 truncate" title={ct.tile}>
                        {ct.project} • {ct.tile}
                      </span>
                      <a
                        href={ct.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-cyan-400 hover:text-cyan-300 shrink-0 font-semibold"
                      >
                        .copc.laz ↓
                      </a>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Built Silos Library */}
        {siloLibrary.length > 0 && (
          <div className="pt-3 border-t border-gray-800 space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-400">
              Rendered Silo Library ({siloLibrary.length})
            </h3>
            <div className="grid grid-cols-1 gap-1.5 max-h-48 overflow-y-auto pr-1">
              {siloLibrary.map((item) => (
                <button
                  key={item.slug}
                  onClick={() => handleLoadLibrarySilo(item.slug)}
                  className={`px-2.5 py-1.5 rounded text-left text-xs border transition-colors flex items-center justify-between ${
                    activeSilo?.slug === item.slug
                      ? 'bg-cyan-950/60 border-cyan-500/60 text-cyan-200'
                      : 'bg-gray-900/40 hover:bg-gray-800/70 border-gray-800 text-gray-300'
                  }`}
                >
                  <span className="truncate font-medium">{item.silo.site || item.slug}</span>
                  <span className="font-mono text-[10px] text-amber-300 ml-2 shrink-0">
                    {item.silo.density_pts_m2
                      ? `${item.silo.density_pts_m2} pts/m²`
                      : item.silo.grid_resolution_m
                      ? `${item.silo.grid_resolution_m}m`
                      : item.silo.borden}
                  </span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Fullscreen Lightbox */}
      {lightboxUrl && (
        <div
          onClick={() => setLightboxUrl(null)}
          className="fixed inset-0 z-50 bg-black/90 backdrop-blur-sm flex items-center justify-center p-4 cursor-zoom-out"
        >
          <img
            src={lightboxUrl}
            alt="Full resolution LiDAR render"
            className="max-w-full max-h-full rounded-lg border border-gray-700 shadow-2xl"
          />
        </div>
      )}
    </div>
  );
};

export default ResultsPanel;
