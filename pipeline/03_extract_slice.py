# 03 — Download a COPC tile and crop an archaeology slice to NPZ + colored PLY.
# Defaults reproduce the Fort George & Buckingham House hero slice.
# Usage: python 03_extract_slice.py [tile_url] [e0 e1 n0 n1]
import os, sys, urllib.request
import laspy
import numpy as np
import matplotlib

DEFAULT_URL = ("https://canelevation-lidar-point-clouds.s3.ca-central-1.amazonaws.com/"
               "pointclouds_nuagespoints/NRCAN/Frog_Lake_2024/"
               "AB_ExistingLiDAR2026_20241015_NAD83CSRS_UTMZ12_1Km_E5150_N59680_CLASS.copc.laz")
# UTM 12N (EPSG:2956) box around both forts, the ravine and the river bluff
DEFAULT_BOX = (515330, 515930, 5968180, 5968680)
NOISE_CLASSES = (7, 18)


def write_ply(path, pts, rgb):
    n = len(pts)
    hdr = (b"ply\nformat binary_little_endian 1.0\n" + f"element vertex {n}\n".encode()
           + b"property float x\nproperty float y\nproperty float z\n"
           + b"property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n")
    rec = np.zeros(n, dtype=[("x", "<f4"), ("y", "<f4"), ("z", "<f4"),
                             ("r", "u1"), ("g", "u1"), ("b", "u1")])
    rec["x"], rec["y"], rec["z"] = pts[:, 0], pts[:, 1], pts[:, 2]
    rec["r"], rec["g"], rec["b"] = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    with open(path, "wb") as f:
        f.write(hdr); rec.tofile(f)


def extract(url=DEFAULT_URL, box=DEFAULT_BOX, out_dir="../data", max_ply_points=4_000_000):
    os.makedirs(out_dir, exist_ok=True)
    local = os.path.join(out_dir, os.path.basename(url))
    if not os.path.exists(local):
        print("downloading tile …")
        urllib.request.urlretrieve(url, local)
    las = laspy.read(local)
    e0, e1, n0, n1 = box
    m = (las.x >= e0) & (las.x < e1) & (las.y >= n0) & (las.y < n1)
    for nc in NOISE_CLASSES:
        m &= las.classification != nc
    xyz = np.column_stack([las.x[m], las.y[m], las.z[m]]).astype(np.float32) - [e0, n0, 0]
    cls = np.asarray(las.classification[m])
    inten = np.asarray(las.intensity[m], dtype=np.float32)
    print(f"slice: {len(xyz):,} pts, {len(xyz)/((e1-e0)*(n1-n0)):.1f} pts/m²")

    np.savez_compressed(os.path.join(out_dir, "slice.npz"),
                        xyz=xyz, cls=cls, inten=inten, origin=[e0, n0], epsg=2956)

    # colored PLY: copper ground / green canopy, intensity-modulated
    zn = (xyz[:, 2] - xyz[:, 2].min()) / np.ptp(xyz[:, 2])
    iw = np.clip(inten / np.percentile(inten, 98), 0.25, 1.0)
    g = cls == 2
    c = np.zeros((len(xyz), 3))
    c[g] = matplotlib.colormaps["copper"](zn[g])[:, :3]
    c[~g] = np.array([0.18, 0.65, 0.47]) * (0.3 + 0.7 * zn[~g, None])
    c = (c * (0.55 + 0.45 * iw[:, None]) * 255).astype(np.uint8)
    idx = np.random.default_rng(42).choice(len(xyz), min(max_ply_points, len(xyz)), replace=False)
    write_ply(os.path.join(out_dir, "forts_slice_4M.ply"), xyz[idx], c[idx])
    print("wrote slice.npz + forts_slice_4M.ply")


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_URL
    box = tuple(map(float, sys.argv[2:6])) if len(sys.argv) == 6 else DEFAULT_BOX
    extract(url, box)
