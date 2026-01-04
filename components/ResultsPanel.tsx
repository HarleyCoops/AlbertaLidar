import React, { useState } from 'react';
import type { LatLngLiteral } from '../types';
import type { LidarSearchResult, LidarProject, CoordinateSystemData } from '../services/lidarService';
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

const CoordSystemCard: React.FC<{ data: CoordinateSystemData }> = ({ data }) => (
  <div className="space-y-2 p-3 bg-gray-800/30 rounded-lg">
    <h5 className="text-sm font-semibold text-gray-300 uppercase">{data.name}</h5>
    <FtpLink label="Digital Terrain Model (DTM)" url={data.ftpDtm} />
    <FtpLink label="Digital Surface Model (DSM)" url={data.ftpDsm} />
  </div>
);

const ProjectCard: React.FC<{ project: LidarProject; isExpanded?: boolean }> = ({ project, isExpanded = false }) => {
  const [expanded, setExpanded] = useState(isExpanded);
  const yearDisplay = project.yearMax && project.yearMax !== project.yearMin
    ? `${project.yearMin}-${project.yearMax}`
    : project.yearMin;

  return (
    <div className="border border-gray-700 rounded-lg overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full p-4 bg-gray-800/50 hover:bg-gray-800 transition-colors text-left flex items-center justify-between"
      >
        <div>
          <h4 className="font-semibold text-cyan-300">{project.projectName}</h4>
          <p className="text-xs text-gray-400">
            {project.provider} &bull; {yearDisplay}
          </p>
        </div>
        <span className="text-gray-400 text-xl">{expanded ? '−' : '+'}</span>
      </button>

      {expanded && (
        <div className="p-4 space-y-4 bg-gray-900/30">
          <div className="p-3 bg-blue-900/30 border border-blue-700 rounded-lg text-sm text-blue-200">
            <div className="flex items-center font-semibold mb-2">
              <InfoIcon className="w-4 h-4 mr-2" />
              FTP Directory Access
            </div>
            <p className="text-blue-100 text-xs">
              These links open FTP directories containing GeoTIFF tiles. Use an FTP client or browser to download individual files.
            </p>
          </div>

          {project.coordinateSystems.length > 0 ? (
            <div className="space-y-3">
              {project.coordinateSystems.map((cs, idx) => (
                <CoordSystemCard key={idx} data={cs} />
              ))}
            </div>
          ) : (
            <p className="text-gray-500 text-sm italic">No download paths available.</p>
          )}
        </div>
      )}
    </div>
  );
};

const ResultsDisplay: React.FC<{ data: LidarSearchResult; location: LatLngLiteral }> = ({ data, location }) => (
  <div className="space-y-6 w-full">
    <div>
      <h2 className="text-2xl font-bold text-cyan-300 tracking-wide">
        {data.numberMatched} Project{data.numberMatched !== 1 ? 's' : ''} Found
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
        Files are GeoTIFF format at 1m or 2m resolution.
      </p>
    </div>

    <div className="space-y-3">
      <h3 className="text-lg font-semibold text-white">Available Projects</h3>
      {data.projects.map((project, index) => (
        <ProjectCard key={project.projectName} project={project} isExpanded={index === 0} />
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
