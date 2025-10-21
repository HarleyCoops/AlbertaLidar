
import React, { useState } from 'react';
import type { LidarData, LatLngLiteral } from '../types';
import { InfoIcon, LocationMarkerIcon, ExclamationIcon } from './icons';

interface ResultsPanelProps {
  isLoading: boolean;
  error: string | null;
  data: LidarData | null;
  selectedLocation: LatLngLiteral | null;
}

const LoadingSpinner: React.FC = () => (
    <div className="flex flex-col items-center justify-center text-center space-y-4">
        <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-cyan-400"></div>
        <p className="text-lg text-gray-300">Contacting Gemini...</p>
        <p className="text-sm text-gray-500">Analyzing geographic data to find the best LiDAR match.</p>
    </div>
);

const InitialState: React.FC = () => (
    <div className="text-center p-6 space-y-4">
        <LocationMarkerIcon className="w-16 h-16 mx-auto text-cyan-400" />
        <h2 className="text-2xl font-bold text-white">Find Alberta LiDAR Data</h2>
        <p className="text-gray-400">
            Click anywhere on the map of Alberta to drop a pin. We'll use AI to find the highest-resolution public LiDAR data available for that exact location.
        </p>
    </div>
);

const ErrorState: React.FC<{ error: string }> = ({ error }) => (
    <div className="m-4 p-4 border border-red-500/30 bg-red-500/10 rounded-lg text-center space-y-3">
        <ExclamationIcon className="w-12 h-12 mx-auto text-red-400" />
        <h3 className="text-xl font-semibold text-red-300">An Error Occurred</h3>
        <p className="text-red-400">{error}</p>
        <p className="text-xs text-gray-500">Please try a different location or check your API key configuration.</p>
    </div>
);

const CopyableInput: React.FC<{ label: string; value: string }> = ({ label, value }) => {
    const [copied, setCopied] = useState(false);
    const handleCopy = () => {
        navigator.clipboard.writeText(value);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    return (
        <div>
            <label className="text-xs font-semibold text-gray-400 uppercase tracking-wider">{label}</label>
            <div className="flex items-center bg-gray-800 rounded-md p-2 mt-1">
                <input
                    type="text"
                    value={value}
                    readOnly
                    className="flex-grow bg-transparent text-cyan-300 text-sm focus:outline-none font-mono"
                    aria-label={label}
                />
                <button
                    onClick={handleCopy}
                    className="ml-2 px-3 py-1 bg-cyan-600 hover:bg-cyan-500 rounded text-white text-sm transition-colors duration-200 w-20 text-center"
                    aria-live="polite"
                >
                    {copied ? 'Copied!' : 'Copy'}
                </button>
            </div>
        </div>
    );
};

const FtpFileDisplay: React.FC<{ label: string; url: string }> = ({ label, url }) => {
    if (!url) {
        return (
            <div className="p-4 bg-gray-900/50 rounded-lg border border-gray-700 flex items-center justify-between">
                <p className="font-medium text-gray-400">{label}</p>
                <span className="text-sm text-gray-500 italic">Not available</span>
            </div>
        );
    }
    
    let fullPath = '';
    try {
        const ftpUrl = url.replace(/^https?:\/\//, 'ftp://');
        const urlObject = new URL(ftpUrl);
        fullPath = urlObject.pathname;
    } catch (e) {
        fullPath = "Invalid URL format from API";
    }


    return (
        <div className="p-4 bg-gray-900/50 rounded-lg border border-gray-700">
             <p className="font-medium text-white mb-2">{label}</p>
            <CopyableInput label="Full Remote Path" value={fullPath} />
        </div>
    );
};


const ResultsDisplay: React.FC<{ data: LidarData, location: LatLngLiteral }> = ({ data, location }) => (
    <div className="space-y-6 w-full">
        <div>
            <h2 className="text-2xl font-bold text-cyan-300 tracking-wide break-words">{data.projectName}</h2>
            <p className="text-sm text-gray-400">
                Lat: {location.lat.toFixed(5)}, Lng: {location.lng.toFixed(5)}
            </p>
        </div>
        
        <div className="p-4 bg-gray-900/50 rounded-lg space-y-2 border border-gray-700">
            <h3 className="flex items-center text-sm font-semibold text-gray-400 uppercase tracking-wider">
                <InfoIcon className="w-4 h-4 mr-2" />
                AI Analysis
            </h3>
            <p className="text-gray-300 text-sm font-light italic">"{data.reasoning}"</p>
        </div>

        <div className="space-y-4">
            <h3 className="text-lg font-semibold text-white">Download Files</h3>
            <div className="p-4 bg-blue-900/30 border border-blue-700 rounded-lg text-sm text-blue-200 space-y-3">
                <div className="flex items-center font-semibold">
                    <InfoIcon className="w-5 h-5 mr-2 flex-shrink-0" />
                    <span>How to Download with an FTP Client</span>
                </div>
                <ol className="list-decimal list-inside space-y-2 pl-2 text-blue-100 font-light">
                    <li>
                        For <strong>Host</strong>, enter: <code className="bg-gray-700 px-1.5 py-0.5 rounded text-cyan-300">ftp.maps.canada.ca</code> and connect.
                    </li>
                    <li>
                        Below, copy the <strong>Full Remote Path</strong> for the desired file (DEM or DSM).
                    </li>
                    <li>
                       In your FTP client, paste the copied path into the server's path input field (it's usually located directly under the Host/Port connection bar).
                    </li>
                    <li>
                        Press Enter. This will take you directly to the file's location.
                    </li>
                    <li>
                        Drag the file from the server file list to your computer's file list to download.
                    </li>
                </ol>
            </div>
            
            <FtpFileDisplay label="Digital Elevation Model (DEM)" url={data.demUrl} />
            <FtpFileDisplay label="Digital Surface Model (DSM)" url={data.dsmUrl} />
        </div>
    </div>
);


const ResultsPanel: React.FC<ResultsPanelProps> = ({ isLoading, error, data, selectedLocation }) => {
  return (
    <div className="p-6 h-full flex flex-col">
        <header className="pb-4 border-b border-gray-700 mb-6">
            <h1 className="text-3xl font-bold text-white">LiDAR<span className="text-cyan-400">Finder</span></h1>
            <p className="text-sm text-gray-400">AI-Powered Data Discovery</p>
        </header>
        <div className="flex-grow flex items-center justify-center">
            {isLoading && <LoadingSpinner />}
            {!isLoading && error && <ErrorState error={error} />}
            {!isLoading && !error && data && selectedLocation && <ResultsDisplay data={data} location={selectedLocation} />}
            {!isLoading && !error && !data && <InitialState />}
        </div>
        <footer className="pt-4 text-center text-xs text-gray-600 mt-6 border-t border-gray-700">
            <p>Data sourced from Natural Resources Canada. AI analysis by Google Gemini.</p>
        </footer>
    </div>
  );
};

export default ResultsPanel;