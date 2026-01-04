import React, { useState } from 'react';
import type { LatLngLiteral } from '../types';
import type { LidarSearchResult, LidarTile } from '../services/lidarService';
import { InfoIcon, LocationMarkerIcon, ExclamationIcon, DownloadIcon } from './icons';

interface ResultsPanelProps {
  isLoading: boolean;
  error: string | null;
  data: LidarSearchResult | null;
  selectedLocation: LatLngLiteral | null;
}

const LoadingSpinner: React.FC = () => (
  <div className="flex flex-col items-center justify-center text-center space-y-4">
    <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-cyan-400"></div>
    <p className="text-lg text-gray-300">Searching LiDAR Database...</p>
    <p className="text-sm text-gray-500">Querying Natural Resources Canada</p>
  </div>
);

const InitialState: React.FC = () => (
  <div className="text-center p-6 space-y-4">
    <LocationMarkerIcon className="w-16 h-16 mx-auto text-cyan-400" />
    <h2 className="text-2xl font-bold text-white">Find Alberta LiDAR Data</h2>
    <p className="text-gray-400">
      Click anywhere on the map to drop a pin. We'll search the Natural Resources Canada database for available high-resolution LiDAR data at that location.
    </p>
  </div>
);

const ErrorState: React.FC<{ error: string }> = ({ error }) => (
  <div className="m-4 p-4 border border-red-500/30 bg-red-500/10 rounded-lg text-center space-y-3">
    <ExclamationIcon className="w-12 h-12 mx-auto text-red-400" />
    <h3 className="text-xl font-semibold text-red-300">An Error Occurred</h3>
    <p className="text-red-400">{error}</p>
    <p className="text-xs text-gray-500">Please try again or select a different location.</p>
  </div>
);

const NoDataState: React.FC<{ location: LatLngLiteral }> = ({ location }) => (
  <div className="m-4 p-4 border border-yellow-500/30 bg-yellow-500/10 rounded-lg text-center space-y-3">
    <ExclamationIcon className="w-12 h-12 mx-auto text-yellow-400" />
    <h3 className="text-xl font-semibold text-yellow-300">No LiDAR Data Available</h3>
    <p className="text-yellow-200/80">
      No high-resolution LiDAR data was found for this location.
    </p>
    <p className="text-sm text-gray-400">
      Lat: {location.lat.toFixed(5)}, Lng: {location.lng.toFixed(5)}
    </p>
    <p className="text-xs text-gray-500 mt-4">
      LiDAR coverage varies across Canada. Try selecting a location in a major urban area or known survey region.
    </p>
  </div>
);

const FtpLink: React.FC<{ label: string; url: string }> = ({ label, url }) => {
  const [copied, setCopied] = useState(false);

  if (!url) return null;

  const handleCopy = () => {
    navigator.clipboard.writeText(url);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="p-3 bg-gray-900/50 rounded-lg border border-gray-700">
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm font-medium text-gray-300">{label}</span>
        <a
          href={url}
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center gap-1 px-2 py-1 bg-cyan-600 hover:bg-cyan-500 rounded text-white text-xs transition-colors"
        >
          <DownloadIcon className="w-3 h-3" />
          Open FTP
        </a>
      </div>
      <div className="flex items-center bg-gray-800 rounded p-2">
        <input
          type="text"
          value={url}
          readOnly
          className="flex-grow bg-transparent text-cyan-300 text-xs focus:outline-none font-mono truncate"
          aria-label={label}
        />
        <button
          onClick={handleCopy}
          className="ml-2 px-2 py-1 bg-gray-700 hover:bg-gray-600 rounded text-white text-xs transition-colors"
        >
          {copied ? 'Copied!' : 'Copy'}
        </button>
      </div>
    </div>
  );
};

const DownloadButton: React.FC<{ label: string; url: string; primary?: boolean }> = ({ label, url, primary = false }) => {
  if (!url) return null;

  const filename = url.split('/').pop() || 'file';

  return (
    <a
      href={url}
      download={filename}
      className={`flex items-center justify-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
        primary
          ? 'bg-cyan-600 hover:bg-cyan-500 text-white'
          : 'bg-gray-700 hover:bg-gray-600 text-gray-200'
      }`}
    >
      <DownloadIcon className="w-4 h-4" />
      {label}
    </a>
  );
};

const TileCard: React.FC<{ tile: LidarTile; isExpanded?: boolean }> = ({ tile, isExpanded = false }) => {
  const [expanded, setExpanded] = useState(isExpanded);
  const [qgisStatus, setQgisStatus] = useState<string>('');
  const [blenderStatus, setBlenderStatus] = useState<string>('');

  const yearDisplay = tile.yearMax && tile.yearMax !== tile.yearMin
    ? `${tile.yearMin}-${tile.yearMax}`
    : tile.yearMin;

  const handleSendToQGIS = async () => {
    const mcpCommand = `Load this LiDAR tile into QGIS with hillshade styling:

URL: ${tile.dtmUrl}
Layer Name: ${tile.tileName}
Style: hillshade

Use the qgis-mcp server's load_lidar_tile tool.`;

    try {
      await navigator.clipboard.writeText(mcpCommand);
      setQgisStatus('Copied! Paste in Claude Code');
      setTimeout(() => setQgisStatus(''), 3000);
    } catch (err) {
      setQgisStatus('Copy failed');
      setTimeout(() => setQgisStatus(''), 2000);
    }
  };

  const handleSendToBlender = async () => {
    const mcpCommand = `Render this LiDAR tile as a cinematic flyover in Blender:

1. First download the DEM file using qgis-mcp download_file:
   URL: ${tile.dtmUrl}

2. Then use blender-mcp execute_blender_code to run the terrain renderer:
   - Import lidar_terrain_renderer from C:/Users/chris/AlbertaLidar/peter-fidler
   - Call render_terrain with the downloaded DEM path
   - z_exaggeration: 1.25
   - render_frames: 120
   - output_dir: C:/Users/chris/LidarRenders
   - render_type: animation`;

    try {
      await navigator.clipboard.writeText(mcpCommand);
      setBlenderStatus('Copied! Paste in Claude Code');
      setTimeout(() => setBlenderStatus(''), 3000);
    } catch (err) {
      setBlenderStatus('Copy failed');
      setTimeout(() => setBlenderStatus(''), 2000);
    }
  };

  const dtmFilename = tile.dtmUrl.split('/').pop() || '';
  const dsmFilename = tile.dsmUrl.split('/').pop() || '';

  return (
    <div className="border border-gray-700 rounded-lg overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full p-4 bg-gray-800/50 hover:bg-gray-800 transition-colors text-left flex items-center justify-between"
      >
        <div>
          <h4 className="font-semibold text-cyan-300">{tile.tileName}</h4>
          <p className="text-xs text-gray-400">
            {tile.projectName} &bull; {yearDisplay} &bull; {tile.resolution} resolution
          </p>
          <p className="text-xs text-gray-500">
            ~{tile.tileAreaSqKm.toFixed(1)} km² ({(tile.tileAreaSqKm * 0.386102).toFixed(1)} sq mi)
          </p>
        </div>
        <span className="text-gray-400 text-xl">{expanded ? '−' : '+'}</span>
      </button>

      {expanded && (
        <div className="p-4 space-y-4 bg-gray-900/30">
          <div className="p-3 bg-green-900/30 border border-green-700 rounded-lg text-sm text-green-200">
            <div className="flex items-center font-semibold mb-2">
              <DownloadIcon className="w-4 h-4 mr-2" />
              Direct GeoTIFF Downloads
            </div>
            <p className="text-green-100 text-xs">
              Click to download the exact tile file. Open directly in QGIS or any GIS software.
            </p>
          </div>

          <div className="space-y-3">
            <div className="space-y-2">
              <h5 className="text-sm font-semibold text-gray-300">Primary Data</h5>
              <div className="grid grid-cols-2 gap-2">
                <DownloadButton label="DTM" url={tile.dtmUrl} primary />
                <DownloadButton label="DSM" url={tile.dsmUrl} primary />
              </div>
              <div className="text-xs text-gray-500 font-mono break-all">
                {dtmFilename && <p>DTM: {dtmFilename}</p>}
                {dsmFilename && <p>DSM: {dsmFilename}</p>}
              </div>
            </div>

            <div className="space-y-2">
              <h5 className="text-sm font-semibold text-cyan-400 flex items-center gap-2">
                PeterFidler Tools
              </h5>
              <div className="grid grid-cols-2 gap-2">
                <button
                  className="flex flex-col items-center justify-center gap-1 px-4 py-2 rounded-lg text-sm font-medium bg-purple-600/50 hover:bg-purple-600 text-white transition-colors border border-purple-400/30"
                  onClick={handleSendToQGIS}
                >
                  <span className="text-xs">QGIS</span>
                  {qgisStatus && <span className="text-[10px] text-green-300">{qgisStatus}</span>}
                </button>
                <button
                  className="flex flex-col items-center justify-center gap-1 px-4 py-2 rounded-lg text-sm font-medium bg-orange-600/50 hover:bg-orange-600 text-white transition-colors border border-orange-400/30"
                  onClick={handleSendToBlender}
                >
                  <span className="text-xs">Blender</span>
                  {blenderStatus && <span className="text-[10px] text-green-300">{blenderStatus}</span>}
                </button>
              </div>
              <p className="text-[10px] text-gray-500">Click to copy MCP command → paste in Claude Code</p>
            </div>

            {(tile.hillshadeUrl || tile.slopeUrl || tile.aspectUrl) && (
              <div className="space-y-2">
                <h5 className="text-sm font-semibold text-gray-300">Derived Products</h5>
                <div className="grid grid-cols-3 gap-2">
                  <DownloadButton label="Hillshade" url={tile.hillshadeUrl} />
                  <DownloadButton label="Slope" url={tile.slopeUrl} />
                  <DownloadButton label="Aspect" url={tile.aspectUrl} />
                </div>
              </div>
            )}
          </div>

          <div className="text-xs text-gray-500 pt-2 border-t border-gray-700">
            <p><strong>Coordinate System:</strong> {tile.coordSystem}</p>
            <p><strong>Provider:</strong> {tile.provider}</p>
          </div>
        </div>
      )}
    </div>
  );
};

const ResultsDisplay: React.FC<{ data: LidarSearchResult; location: LatLngLiteral }> = ({ data, location }) => (
  <div className="space-y-6 w-full">
    <div>
      <h2 className="text-2xl font-bold text-cyan-300 tracking-wide">
        {data.tiles.length} Tile{data.tiles.length !== 1 ? 's' : ''} Found
      </h2>
      <p className="text-sm text-gray-400">
        Lat: {location.lat.toFixed(5)}, Lng: {location.lng.toFixed(5)}
      </p>
    </div>

    <div className="p-4 bg-gray-900/50 rounded-lg space-y-2 border border-gray-700">
      <h3 className="flex items-center text-sm font-semibold text-gray-400 uppercase tracking-wider">
        <InfoIcon className="w-4 h-4 mr-2" />
        About These Files
      </h3>
      <p className="text-gray-300 text-sm">
        High-Resolution Digital Elevation Model (HRDEM) data from Natural Resources Canada.
        DTM shows bare-earth elevation, DSM includes buildings and vegetation.
        Click to download the exact GeoTIFF tile for your location.
      </p>
    </div>

    <div className="space-y-3">
      <h3 className="text-lg font-semibold text-white">Available Tiles</h3>
      {data.tiles.map((tile, index) => (
        <TileCard key={tile.dtmUrl || index} tile={tile} isExpanded={index === 0} />
      ))}
    </div>
  </div>
);

const ResultsPanel: React.FC<ResultsPanelProps> = ({ isLoading, error, data, selectedLocation }) => {
  return (
    <div className="p-6 h-full flex flex-col">
      <header className="pb-4 border-b border-gray-700 mb-6">
        <h1 className="text-3xl font-bold text-white">LiDAR<span className="text-cyan-400">Finder</span></h1>
        <p className="text-sm text-gray-400">Natural Resources Canada HRDEM Data</p>
      </header>
      <div className="flex-grow flex items-center justify-center overflow-y-auto">
        {isLoading && <LoadingSpinner />}
        {!isLoading && error && <ErrorState error={error} />}
        {!isLoading && !error && data && !data.found && selectedLocation && (
          <NoDataState location={selectedLocation} />
        )}
        {!isLoading && !error && data && data.found && selectedLocation && (
          <ResultsDisplay data={data} location={selectedLocation} />
        )}
        {!isLoading && !error && !data && <InitialState />}
      </div>
      <footer className="pt-4 text-center text-xs text-gray-600 mt-6 border-t border-gray-700">
        <p>Data sourced from Natural Resources Canada ESRI REST API.</p>
      </footer>
    </div>
  );
};

export default ResultsPanel;
