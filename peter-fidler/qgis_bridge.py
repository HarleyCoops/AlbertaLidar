from qgis.core import QgsRasterLayer, QgsProject
import requests
import os

def load_lidar_from_url(url, name="LiDAR_Tile"):
    """
    Download a LiDAR file from a URL and load it into QGIS.
    """
    # 1. Download the file
    filename = url.split('/')[-1]
    temp_path = os.path.join(os.path.expanduser("~"), "Downloads", filename)
    
    print(f"Downloading {url} to {temp_path}...")
    response = requests.get(url, stream=True)
    if response.status_code == 200:
        with open(temp_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
    else:
        print(f"Failed to download. Status code: {response.status_code}")
        return

    # 2. Load into QGIS
    layer = QgsRasterLayer(temp_path, name)
    if not layer.isValid():
        print("Layer failed to load!")
    else:
        QgsProject.instance().addMapLayer(layer)
        print(f"Successfully added {name} to project.")

# Example usage (run within QGIS Python Console):
# load_lidar_from_url("https://example.com/lidar.tif")
