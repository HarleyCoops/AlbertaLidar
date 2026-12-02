import React, { useEffect, useRef, useState } from 'react';
import type { Web3DPayload } from '../services/lidarService';

interface Terrain3DViewerProps {
  data: Web3DPayload;
  onClose?: () => void;
}

const Terrain3DViewer: React.FC<Terrain3DViewerProps> = ({ data, onClose }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [viewMode, setViewMode] = useState<'surface' | 'points'>(
    data.points && data.points.length > 0 ? 'points' : 'surface'
  );
  const [groundOnly, setGroundOnly] = useState<boolean>(false);
  const [showDetections, setShowDetections] = useState<boolean>(true);
  const [zExag, setZExag] = useState<number>(data.z_max_m - data.z_min_m < 80 ? 2.5 : 1.4);

  const camRef = useRef({
    yaw: -0.62,
    pitch: 0.68,
    zoom: 1.05,
    panX: 0,
    panY: 0,
    dragging: false,
    panMode: false,
    lastX: 0,
    lastY: 0,
  });

  const [, forceTick] = useState(0);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = canvas.getBoundingClientRect();
    const W = Math.max(320, Math.floor(rect.width * dpr));
    const H = Math.max(240, Math.floor(rect.height * dpr));
    if (canvas.width !== W || canvas.height !== H) {
      canvas.width = W;
      canvas.height = H;
    }

    ctx.fillStyle = '#090d13';
    ctx.fillRect(0, 0, W, H);

    const { yaw, pitch, zoom, panX, panY } = camRef.current;
    const cosY = Math.cos(yaw);
    const sinY = Math.sin(yaw);
    const cosP = Math.cos(pitch);
    const sinP = Math.sin(pitch);

    const cxM = data.width_m * 0.5;
    const cyM = data.height_m * 0.5;
    const czM = (data.z_min_m + data.z_max_m) * 0.5;
    const span = Math.max(data.width_m, data.height_m, 1);
    const scale = (Math.min(W, H) * 0.62 * zoom) / span;

    const project = (x: number, y: number, z: number): [number, number, number] => {
      const dx = x - cxM;
      const dy = y - cyM;
      const dz = (z - czM) * zExag;
      const rx = dx * cosY - dy * sinY;
      const ry = dx * sinY + dy * cosY;
      const sy = ry * sinP - dz * cosP;
      const depth = ry * cosP + dz * sinP;
      const px = W * 0.5 + panX * dpr + rx * scale;
      const py = H * 0.54 + panY * dpr + sy * scale;
      return [px, py, depth];
    };

    if (viewMode === 'points' && data.points && data.points.length > 0) {
      const pts = data.points;
      const projected: Array<[number, number, number, number, number, number]> = [];
      for (let i = 0; i < pts.length; i++) {
        const p = pts[i];
        if (groundOnly && p[6] !== 2) continue;
        const [px, py, depth] = project(p[0], p[1], p[2]);
        if (px < -10 || px > W + 10 || py < -10 || py > H + 10) continue;
        projected.push([px, py, depth, p[3], p[4], p[5]]);
      }
      // Painter's depth sort (far to near)
      projected.sort((a, b) => b[2] - a[2]);
      const ptSize = Math.max(1.6 * dpr, Math.min(4.2 * dpr, 2.2 * dpr * zoom));
      for (let i = 0; i < projected.length; i++) {
        const q = projected[i];
        ctx.fillStyle = `rgb(${q[3]},${q[4]},${q[5]})`;
        ctx.fillRect(q[0] - ptSize * 0.5, q[1] - ptSize * 0.5, ptSize, ptSize);
      }
    } else {
      // 3D Shaded LRM Surface Quad Mesh
      const rows = data.grid_rows;
      const cols = data.grid_cols;
      const dxCell = data.width_m / Math.max(cols - 1, 1);
      const dyCell = data.height_m / Math.max(rows - 1, 1);

      const verts: Array<Array<[number, number, number]>> = new Array(rows);
      for (let r = 0; r < rows; r++) {
        const rowArr = new Array<[number, number, number]>(cols);
        const ym = r * dyCell;
        for (let c = 0; c < cols; c++) {
          rowArr[c] = project(c * dxCell, ym, data.elevations[r][c]);
        }
        verts[r] = rowArr;
      }

      interface Quad {
        depth: number;
        p0: [number, number, number];
        p1: [number, number, number];
        p2: [number, number, number];
        p3: [number, number, number];
        color: string;
      }
      const quads: Quad[] = [];
      for (let r = 0; r < rows - 1; r++) {
        for (let c = 0; c < cols - 1; c++) {
          const p0 = verts[r][c];
          const p1 = verts[r][c + 1];
          const p2 = verts[r + 1][c + 1];
          const p3 = verts[r + 1][c];
          const rgb = data.colors_rgb[r][c];
          quads.push({
            depth: (p0[2] + p1[2] + p2[2] + p3[2]) * 0.25,
            p0,
            p1,
            p2,
            p3,
            color: `rgb(${rgb[0]},${rgb[1]},${rgb[2]})`,
          });
        }
      }
      quads.sort((a, b) => b.depth - a.depth);
      for (let i = 0; i < quads.length; i++) {
        const q = quads[i];
        ctx.fillStyle = q.color;
        ctx.strokeStyle = q.color;
        ctx.lineWidth = 0.65;
        ctx.beginPath();
        ctx.moveTo(q.p0[0], q.p0[1]);
        ctx.lineTo(q.p1[0], q.p1[1]);
        ctx.lineTo(q.p2[0], q.p2[1]);
        ctx.lineTo(q.p3[0], q.p3[1]);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      }
    }

    // Overlay 3D detections (pits & rings)
    if (showDetections) {
      const sampleZ = (xm: number, ym: number): number => {
        const c = Math.min(
          data.grid_cols - 1,
          Math.max(0, Math.round((xm / Math.max(data.width_m, 1)) * (data.grid_cols - 1)))
        );
        const r = Math.min(
          data.grid_rows - 1,
          Math.max(0, Math.round((ym / Math.max(data.height_m, 1)) * (data.grid_rows - 1)))
        );
        return data.elevations[r]?.[c] ?? czM;
      };

      for (const pit of data.pits || []) {
        const z = sampleZ(pit.local[0], pit.local[1]);
        const [px, py] = project(pit.local[0], pit.local[1], z + 0.6);
        ctx.strokeStyle = pit.shape_class === 'rectilinear_cellar' ? '#00e5ff' : '#ffd166';
        ctx.lineWidth = 1.8 * dpr;
        ctx.beginPath();
        ctx.arc(px, py, 5.5 * dpr, 0, Math.PI * 2);
        ctx.stroke();
      }
      for (const ring of data.rings || []) {
        const z = sampleZ(ring.local[0], ring.local[1]);
        const [px, py] = project(ring.local[0], ring.local[1], z + 0.6);
        ctx.strokeStyle = '#ff5da2';
        ctx.lineWidth = 2.0 * dpr;
        ctx.setLineDash([4 * dpr, 3 * dpr]);
        ctx.beginPath();
        ctx.arc(px, py, Math.max(7 * dpr, ring.radius_m * scale * 1.3), 0, Math.PI * 2);
        ctx.stroke();
        ctx.setLineDash([]);
      }
    }

    // Draw 3D North Compass in corner
    const compX = W - 46 * dpr;
    const compY = H - 44 * dpr;
    const arm = 22 * dpr;
    const nx = -sinY * arm;
    const ny = -cosY * sinP * arm;
    ctx.strokeStyle = '#00e5ff';
    ctx.lineWidth = 2.2 * dpr;
    ctx.beginPath();
    ctx.moveTo(compX, compY);
    ctx.lineTo(compX + nx, compY + ny);
    ctx.stroke();
    ctx.fillStyle = '#00e5ff';
    ctx.font = `bold ${11 * dpr}px sans-serif`;
    ctx.fillText('N', compX + nx * 1.25 - 4 * dpr, compY + ny * 1.25 + 4 * dpr);
  });

  const handleMouseDown = (e: React.MouseEvent) => {
    camRef.current.dragging = true;
    camRef.current.panMode = e.button === 2 || e.shiftKey;
    camRef.current.lastX = e.clientX;
    camRef.current.lastY = e.clientY;
  };

  const handleMouseMove = (e: React.MouseEvent) => {
    if (!camRef.current.dragging) return;
    const dx = e.clientX - camRef.current.lastX;
    const dy = e.clientY - camRef.current.lastY;
    camRef.current.lastX = e.clientX;
    camRef.current.lastY = e.clientY;
    if (camRef.current.panMode) {
      camRef.current.panX += dx;
      camRef.current.panY += dy;
    } else {
      camRef.current.yaw += dx * 0.008;
      camRef.current.pitch = Math.max(0.12, Math.min(1.48, camRef.current.pitch + dy * 0.007));
    }
    forceTick((n) => n + 1);
  };

  const handleMouseUp = () => {
    camRef.current.dragging = false;
  };

  const handleWheel = (e: React.WheelEvent) => {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.12 : 0.89;
    camRef.current.zoom = Math.max(0.35, Math.min(5.5, camRef.current.zoom * factor));
    forceTick((n) => n + 1);
  };

  const resetCam = () => {
    camRef.current.yaw = -0.62;
    camRef.current.pitch = 0.68;
    camRef.current.zoom = 1.05;
    camRef.current.panX = 0;
    camRef.current.panY = 0;
    forceTick((n) => n + 1);
  };

  return (
    <div className="bg-[#090d13] border border-gray-700 rounded-xl overflow-hidden flex flex-col">
      <div className="px-3 py-2 bg-gray-900/90 border-b border-gray-800 flex flex-wrap items-center gap-2 text-xs">
        <span className="font-semibold text-cyan-300 mr-1">3D Terrain &amp; Cloud Orbit</span>
        {data.points && data.points.length > 0 && (
          <div className="flex rounded overflow-hidden border border-gray-700">
            <button
              onClick={() => setViewMode('points')}
              className={`px-2 py-1 ${viewMode === 'points' ? 'bg-cyan-600 text-white' : 'bg-gray-800 text-gray-300'}`}
            >
              Point Cloud ({(data.points.length / 1000).toFixed(0)}k)
            </button>
            <button
              onClick={() => setViewMode('surface')}
              className={`px-2 py-1 ${viewMode === 'surface' ? 'bg-cyan-600 text-white' : 'bg-gray-800 text-gray-300'}`}
            >
              LRM Surface
            </button>
          </div>
        )}
        {viewMode === 'points' && data.points && data.points.length > 0 && (
          <label className="flex items-center gap-1 text-gray-300 cursor-pointer">
            <input
              type="checkbox"
              checked={groundOnly}
              onChange={(e) => setGroundOnly(e.target.checked)}
              className="accent-cyan-400"
            />
            Bare-earth only
          </label>
        )}
        {(data.pits?.length > 0 || data.rings?.length > 0) && (
          <label className="flex items-center gap-1 text-amber-300 cursor-pointer">
            <input
              type="checkbox"
              checked={showDetections}
              onChange={(e) => setShowDetections(e.target.checked)}
              className="accent-amber-400"
            />
            Markers
          </label>
        )}
        <label className="flex items-center gap-1 text-gray-400 ml-auto">
          VE {zExag.toFixed(1)}×
          <input
            type="range"
            min="1"
            max="6"
            step="0.2"
            value={zExag}
            onChange={(e) => setZExag(parseFloat(e.target.value))}
            className="w-16 accent-cyan-400"
          />
        </label>
        <button
          onClick={resetCam}
          className="px-2 py-0.5 rounded bg-gray-800 hover:bg-gray-700 text-gray-300 border border-gray-700"
        >
          Reset
        </button>
        {onClose && (
          <button
            onClick={onClose}
            className="px-2 py-0.5 rounded bg-red-900/50 hover:bg-red-800 text-red-200 border border-red-700/50"
          >
            Close
          </button>
        )}
      </div>

      <canvas
        ref={canvasRef}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
        onWheel={handleWheel}
        onContextMenu={(e) => e.preventDefault()}
        className="w-full h-80 cursor-grab active:cursor-grabbing select-none"
      />

      <div className="px-3 py-1.5 bg-gray-900/70 border-t border-gray-800 flex justify-between text-[11px] text-gray-400">
        <span>Drag: orbit &bull; Shift+Drag: pan &bull; Scroll: zoom</span>
        <span>
          {data.width_m.toFixed(0)}×{data.height_m.toFixed(0)} m &bull; Elev {data.z_min_m.toFixed(0)}–
          {data.z_max_m.toFixed(0)} m
        </span>
      </div>
    </div>
  );
};

export default Terrain3DViewer;
