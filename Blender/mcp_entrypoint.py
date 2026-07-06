"""
MCP-friendly entrypoint for the Blender rotating spot demo.

This module provides a simple wrapper around the core render function
that returns metadata in a structured format suitable for MCP integration.

Usage as Python module:
    from Blender.mcp_entrypoint import render_rotating_spot

    result = render_rotating_spot(
        lat=50.0383,
        lon=-110.6766,
        label="South Saskatchewan River test",
        radius=120.0,
        frames=180,
        output_dir="./Blender/output"
    )

    print(f"Rendered to: {result['output_path']}")
    print(f"Duration: {result['duration_seconds']}s")

Usage as CLI (for subprocess):
    blender --background --python Blender/mcp_entrypoint.py -- \
      --lat 50.0383 --lon -110.6766 \
      --label "South Saskatchewan River test" \
      --radius 120 --frames 180 --output ./Blender/output
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, Any, Optional

# Import the core render function
from rotating_spot_demo import build_scene_and_render


def render_rotating_spot(
    lat: float,
    lon: float,
    label: str = "Target",
    radius: float = 80.0,
    frames: int = 120,
    output_dir: str = "./render_output",
    fps: int = 30
) -> Dict[str, Any]:
    """
    Render a rotating camera animation around a geographic point.

    This function wraps the core Blender rendering pipeline and returns
    structured metadata suitable for MCP tool integration.

    Args:
        lat: Latitude in decimal degrees
        lon: Longitude in decimal degrees
        label: Text label for the marker (default: "Target")
        radius: Camera orbit radius in Blender units (default: 80.0)
        frames: Total frames for the orbit animation (default: 120)
        output_dir: Directory where rendered output will be saved (default: "./render_output")
        fps: Frames per second for the animation (default: 30)

    Returns:
        Dict containing:
            - success (bool): Whether the render completed successfully
            - output_path (str): Path to the rendered video file
            - metadata (dict): Render parameters and scene information
            - duration_seconds (float): Video duration in seconds
            - error (str, optional): Error message if render failed

    Raises:
        ValueError: If lat/lon are out of valid range
        RuntimeError: If Blender rendering fails
    """
    # Validate inputs
    if not (-90 <= lat <= 90):
        raise ValueError(f"Latitude must be between -90 and 90, got {lat}")
    if not (-180 <= lon <= 180):
        raise ValueError(f"Longitude must be between -180 and 180, got {lon}")
    if radius <= 0:
        raise ValueError(f"Radius must be positive, got {radius}")
    if frames <= 0:
        raise ValueError(f"Frames must be positive, got {frames}")

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    try:
        # Execute the core render function
        build_scene_and_render(
            lat=lat,
            lon=lon,
            label=label,
            radius=radius,
            frames=frames,
            output_dir=output_path
        )

        # Calculate video duration
        duration_seconds = frames / fps

        # Build the result metadata
        video_path = output_path / "rotating_spot_demo.mp4"
        result = {
            "success": True,
            "output_path": str(video_path.absolute()),
            "metadata": {
                "lat": lat,
                "lon": lon,
                "label": label,
                "camera_radius": radius,
                "frames": frames,
                "fps": fps,
                "resolution": "1920x1080",
                "render_engine": "CYCLES",
                "samples": 64
            },
            "duration_seconds": duration_seconds
        }

        return result

    except Exception as e:
        # Return structured error information
        return {
            "success": False,
            "output_path": None,
            "metadata": {
                "lat": lat,
                "lon": lon,
                "label": label,
                "camera_radius": radius,
                "frames": frames,
                "fps": fps
            },
            "duration_seconds": 0.0,
            "error": str(e)
        }


def main() -> int:
    """
    CLI entrypoint for subprocess integration.

    Parses command-line arguments, executes the render, and prints
    the result as JSON to stdout. Returns 0 on success, 1 on failure.
    """
    parser = argparse.ArgumentParser(
        description="MCP-friendly Blender render entrypoint for rotating spot demo"
    )
    parser.add_argument("--lat", type=float, required=True, help="Latitude in decimal degrees")
    parser.add_argument("--lon", type=float, required=True, help="Longitude in decimal degrees")
    parser.add_argument("--label", type=str, default="Target", help="Text label for the marker")
    parser.add_argument("--radius", type=float, default=80.0, help="Camera orbit radius")
    parser.add_argument("--frames", type=int, default=120, help="Total frames for the orbit animation")
    parser.add_argument("--fps", type=int, default=30, help="Frames per second")
    parser.add_argument("--output", type=str, default="./render_output", help="Directory for rendered output")

    args = parser.parse_args()

    try:
        result = render_rotating_spot(
            lat=args.lat,
            lon=args.lon,
            label=args.label,
            radius=args.radius,
            frames=args.frames,
            output_dir=args.output,
            fps=args.fps
        )

        # Print result as JSON for easy parsing by calling processes
        print(json.dumps(result, indent=2))

        return 0 if result["success"] else 1

    except Exception as e:
        # Print error as JSON
        error_result = {
            "success": False,
            "output_path": None,
            "metadata": {},
            "duration_seconds": 0.0,
            "error": str(e)
        }
        print(json.dumps(error_result, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
