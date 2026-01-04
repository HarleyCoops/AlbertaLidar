
import React, { useState } from 'react';
import type { LidarData, LatLngLiteral } from '../types';
import { InfoIcon, LocationMarkerIcon, ExclamationIcon, DownloadIcon } from './icons';

interface ResultsPanelProps {
  isLoading: boolean;
  error: string | null;
  data: LidarData | null;
  selectedLocation: LatLngLiteral | null;
}

const LoadingSpinner: React.FC = () => (
    <div className="flex flex-col items-center justify-center text-center space-y-6 p-12">
        <div className="relative">
            <div className="animate-spin rounded-full h-24 w-24 border-t-4 border-b-4 border-cyan-500"></div>
            <div className="absolute inset-0 flex items-center justify-center">
                <LocationMarkerIcon className="w-10 h-10 text-cyan-400 animate-pulse" />
            </div>
        </div>
        <div className="space-y-3">
            <p className="text-xl font-bold text-white uppercase tracking-tighter">AI Analysis Active</p>
            <p className="text-xs text-gray-500 max-w-xs mx-auto leading-relaxed">Gemini is searching Natural Resources Canada archives to locate high-res tiles for this coordinate.</p>
        </div>
    </div>
);

const InitialState: React.FC = () => (
    <div className="text-center p-8 space-y-8 h-full flex flex-col justify-center">
        <div className="w-24 h-24 bg-gray-800/50 rounded-3xl flex items-center justify-center mx-auto shadow-2xl border border-white/5">
            <LocationMarkerIcon className="w-12 h-12 text-cyan-500" />
        </div>
        <div className="space-y-4">
            <h2 className="text-3xl font-black text-white leading-none tracking-tighter uppercase">LiDAR Discovery</h2>
            <p className="text-gray-400 text-sm leading-relaxed max-w-xs mx-auto">
                Select any location in Alberta to retrieve 1:1 scale elevation and surface models from public archives.
            </p>
        </div>
        <div className="grid grid-cols-2 gap-4">
            <div className="p-4 bg-gray-800/30 rounded-2xl border border-white/5 group hover:border-cyan-500/30 transition-all">
                <span className="block text-2xl font-black text-cyan-400 group-hover:scale-110 transition-transform">1m</span>
                <span className="text-[8px] text-gray-500 uppercase font-bold tracking-[0.2em]">High Res</span>
            </div>
            <div className="p-4 bg-gray-800/30 rounded-2xl border border-white/5 group hover:border-cyan-500/30 transition-all">
                <span className="block text-2xl font-black text-cyan-400 group-hover:scale-110 transition-transform">.TIF</span>
                <span className="text-[8px] text-gray-500 uppercase font-bold tracking-[0.2em]">GIS Format</span>
            </div>
        </div>
    </div>
);

const LidarFileCard: React.FC<{ label: string; url: string }> = ({ label, url }) => {
    const [status, setStatus] = useState<'idle' | 'fetching' | 'error'>('idle');
    const [copied, setCopied] = useState(false);

    if (!url) return null;

    const handleDownload = async (e: React.MouseEvent) => {
        e.preventDefault();
        setStatus('fetching');
        try {
            // Attempt a fetch-based download to handle potential browser header issues
            const response = await fetch(url);
            if (!response.ok) throw new Error('Network response was not ok');
            const blob = await response.blob();
            const downloadUrl = window.URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = downloadUrl;
            
            // Extract filename from URL
            const fileName = url.split('/').pop() || `${label.replace(/\s+/g, '_')}.tif`;
            link.setAttribute('download', fileName);
            document.body.appendChild(link);
            link.click();
            link.remove();
            window.URL.revokeObjectURL(downloadUrl);
            setStatus('idle');
        } catch (err) {
            console.error("Blob download failed, falling back to direct link", err);
            // Fallback to direct link in new tab
            window.open(url, '_blank');
            setStatus('idle');
        }
    };

    const handleCopyPath = (e: React.MouseEvent) => {
        e.preventDefault();
        try {
            const path = new URL(url).pathname;
            navigator.clipboard.writeText(path);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        } catch {
            navigator.clipboard.writeText(url);
        }
    };

    return (
        <div className="p-5 bg-gray-800/50 rounded-2xl border border-white/5 shadow-xl hover:border-cyan-500/30 transition-all group">
            <div className="flex justify-between items-start mb-4">
                <div>
                    <h4 className="text-white font-black text-xs uppercase tracking-widest">{label}</h4>
                    <span className="text-[9px] text-gray-500 font-mono mt-0.5 block truncate max-w-[200px]">{url.split('/').pop()}</span>
                </div>
                <div className="bg-cyan-500/10 px-2 py-0.5 rounded border border-cyan-500/20 text-[9px] font-black text-cyan-400 uppercase tracking-widest">
                    TIFF
                </div>
            </div>
            
            <div className="flex flex-col gap-2">
                <button 
                    onClick={handleDownload}
                    disabled={status === 'fetching'}
                    className="flex items-center justify-center gap-2 w-full py-4 bg-cyan-600 hover:bg-cyan-500 disabled:bg-gray-700 text-white font-black uppercase text-xs rounded-xl transition-all shadow-lg shadow-cyan-900/20"
                >
                    {status === 'fetching' ? (
                        <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                    ) : (
                        <DownloadIcon className="w-4 h-4" />
                    )}
                    {status === 'fetching' ? 'Requesting...' : 'Direct Download'}
                </button>
                <div className="flex gap-2">
                    <button 
                        onClick={handleCopyPath}
                        className="flex-1 text-[9px] text-gray-400 hover:text-white flex items-center justify-center gap-1.5 py-2.5 border border-white/5 rounded-lg hover:bg-gray-800 transition-all uppercase font-bold tracking-widest"
                    >
                        {copied ? 'Copied' : 'Copy Path'}
                    </button>
                    <a 
                        href={url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex-1 text-[9px] text-gray-400 hover:text-white flex items-center justify-center gap-1.5 py-2.5 border border-white/5 rounded-lg hover:bg-gray-800 transition-all uppercase font-bold tracking-widest"
                    >
                        Open Remote
                    </a>
                </div>
            </div>
        </div>
    );
};

const ResultsDisplay: React.FC<{ data: LidarData, location: LatLngLiteral }> = ({ data, location }) => (
    <div className="space-y-8 w-full p-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
        <header>
            <div className="flex items-center gap-2 mb-2">
                <div className="h-2 w-2 rounded-full bg-cyan-500 animate-pulse"></div>
                <span className="text-[9px] font-black text-gray-500 uppercase tracking-[0.3em]">Project Record Located</span>
            </div>
            <h2 className="text-3xl font-black text-white leading-tight tracking-tighter break-words uppercase">{data.projectName}</h2>
            <div className="flex items-center gap-3 mt-3">
                <div className="px-2 py-1 bg-gray-800 rounded text-[10px] font-mono text-cyan-500 border border-white/5">
                    {location.lat.toFixed(5)}°N
                </div>
                <div className="px-2 py-1 bg-gray-800 rounded text-[10px] font-mono text-cyan-500 border border-white/5">
                    {location.lng.toFixed(5)}°W
                </div>
            </div>
        </header>
        
        <div className="p-5 bg-cyan-500/5 rounded-2xl border border-cyan-500/10 relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-3 opacity-10 group-hover:scale-110 transition-transform">
                <InfoIcon className="w-12 h-12 text-cyan-500" />
            </div>
            <p className="text-gray-300 text-xs leading-relaxed font-medium relative z-10">
                {data.reasoning}
            </p>
        </div>

        <div className="space-y-4">
            <h3 className="text-xs font-black text-white flex items-center gap-2 uppercase tracking-[0.2em]">
                Available Assets
            </h3>
            <div className="grid gap-4">
                <LidarFileCard label="Digital Elevation Model" url={data.demUrl} />
                <LidarFileCard label="Digital Surface Model" url={data.dsmUrl} />
            </div>
        </div>

        <div className="pt-8 border-t border-gray-800">
            <h4 className="text-[10px] font-black text-gray-600 uppercase tracking-[0.3em] mb-4">GIS Integration</h4>
            <div className="p-4 bg-gray-950 rounded-2xl border border-white/5 space-y-3">
                <p className="text-[10px] text-gray-500 leading-relaxed italic">
                    These .tif files are Georeferenced Tagged Image File Format, compatible with ArcGIS, QGIS, and Global Mapper.
                </p>
                <div className="flex gap-2">
                    <div className="flex-1 bg-black/40 p-2 rounded-lg border border-white/5">
                        <span className="block text-[8px] text-gray-600 uppercase font-bold mb-1">Datum</span>
                        <code className="text-[9px] text-cyan-700">NAD83 (CSRS)</code>
                    </div>
                    <div className="flex-1 bg-black/40 p-2 rounded-lg border border-white/5">
                        <span className="block text-[8px] text-gray-600 uppercase font-bold mb-1">Projection</span>
                        <code className="text-[9px] text-cyan-700">UTM Zone 11/12</code>
                    </div>
                </div>
            </div>
        </div>
    </div>
);

const ResultsPanel: React.FC<ResultsPanelProps> = ({ isLoading, error, data, selectedLocation }) => {
  return (
    <div className="flex flex-col h-full bg-[#0d0d0d] overflow-hidden">
        <header className="px-8 py-8 border-b border-gray-800 bg-gray-900/40 backdrop-blur-xl flex items-center justify-between">
            <div className="flex flex-col">
                <h1 className="text-2xl font-black text-white tracking-tighter leading-none">
                    ALBERTA<span className="text-cyan-500">LIDAR</span>
                </h1>
                <span className="text-[9px] font-black text-gray-600 uppercase tracking-[0.4em] mt-1">Data Explorer</span>
            </div>
            <div className="p-2 bg-cyan-600/10 rounded-xl border border-cyan-500/20">
                <DownloadIcon className="w-5 h-5 text-cyan-500" />
            </div>
        </header>

        <div className="flex-grow overflow-y-auto custom-scrollbar">
            {isLoading ? (
                <LoadingSpinner />
            ) : error ? (
                <div className="p-10 text-center flex flex-col items-center justify-center h-full space-y-6">
                    <div className="w-20 h-20 bg-red-500/10 rounded-3xl flex items-center justify-center border border-red-500/20 shadow-2xl">
                        <ExclamationIcon className="w-10 h-10 text-red-500" />
                    </div>
                    <div className="space-y-3">
                        <h3 className="text-xl font-black text-white uppercase tracking-tighter">Scan Interrupted</h3>
                        <p className="text-xs text-gray-500 leading-relaxed max-w-[240px] mx-auto">{error}</p>
                    </div>
                    <button 
                        onClick={() => window.location.reload()}
                        className="px-6 py-3 bg-gray-800 hover:bg-gray-700 text-white text-[10px] font-black uppercase tracking-widest rounded-xl transition-all border border-white/5"
                    >
                        Reset System
                    </button>
                </div>
            ) : data && selectedLocation ? (
                <ResultsDisplay data={data} location={selectedLocation} />
            ) : (
                <InitialState />
            )}
        </div>

        <footer className="px-8 py-6 bg-black border-t border-gray-900 flex items-center justify-between">
            <span className="text-[9px] text-gray-600 font-black uppercase tracking-widest">© 2024 AB-LIDAR-FINDER</span>
            <div className="flex items-center gap-2">
                <div className="h-1.5 w-1.5 rounded-full bg-cyan-500"></div>
                <span className="text-[9px] text-gray-400 font-bold uppercase tracking-widest">GEMINI PRO LIVE</span>
            </div>
        </footer>

        <style>{`
            .custom-scrollbar::-webkit-scrollbar { width: 4px; }
            .custom-scrollbar::-webkit-scrollbar-track { background: transparent; }
            .custom-scrollbar::-webkit-scrollbar-thumb { background: #222; border-radius: 10px; }
            .custom-scrollbar::-webkit-scrollbar-thumb:hover { background: #333; }
        `}</style>
    </div>
  );
};

export default ResultsPanel;
