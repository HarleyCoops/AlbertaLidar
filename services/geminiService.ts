
import { GoogleGenAI, Type } from "@google/genai";
import type { LatLngLiteral, LidarData } from '../types';

const ai = new GoogleGenAI({ apiKey: process.env.API_KEY as string });

export async function findLidarFile(coords: LatLngLiteral): Promise<LidarData> {
  const prompt = `
You are an expert assistant for Geographic Information Systems (GIS) and Canadian public data, specializing in LiDAR datasets.

Your task is to identify the corresponding High Resolution Digital Elevation Model (HRDEM) LiDAR file(s) available from Natural Resources Canada's Open Maps platform for the given geographic coordinates in Alberta, Canada.

Coordinates:
- Latitude: ${coords.lat}
- Longitude: ${coords.lng}

Reference Information:
1.  **Dataset Source**: Natural Resources Canada. More info: https://natural-resources.canada.ca/science-data/data-analysis/geospatial-data-tools-services/new-lidar-derived-data-available-open-maps
2.  **FTP Server**: The data is available on this public FTP server: https://ftp.maps.canada.ca/pub/nrcan_rncan/elevation/hrdem_mnhrs/
3.  **File Naming**: The file naming convention is often in the format YYYY_YYYY_CC_nnnn_utmXX_DA. Your goal is to find the specific project folder (e.g., 'hrdem-ab-calgary-2018') and then identify the correct files.
4.  **Resolution**: Prioritize the highest resolution data available for the location.

Your goal is to return the direct FTP download links for the highest resolution Digital Elevation Model (DEM) and Digital Surface Model (DSM) files for the provided coordinates. If a specific file type isn't available, return an empty string for its URL. Provide a brief reasoning for your selection.

Return the response ONLY in the specified JSON format.
`;

  try {
    const response = await ai.models.generateContent({
      model: 'gemini-2.5-pro',
      contents: prompt,
      config: {
        responseMimeType: 'application/json',
        responseSchema: {
          type: Type.OBJECT,
          properties: {
            projectName: {
              type: Type.STRING,
              description: 'The name of the LiDAR project area covering the coordinates, derived from the FTP folder name (e.g., hrdem-ab-calgary-2018).',
            },
            demUrl: {
              type: Type.STRING,
              description: "The direct FTP URL for the highest resolution Digital Elevation Model (DEM) file. This will be a GeoTIFF (.tif) file, a standard raster format for elevation data.",
            },
            dsmUrl: {
              type: Type.STRING,
              description: "The direct FTP URL for the highest resolution Digital Surface Model (DSM) file. This will be a GeoTIFF (.tif) file, a standard raster format for elevation data.",
            },
            reasoning: {
              type: Type.STRING,
              description: 'A brief explanation of how the files were identified based on the coordinates.'
            }
          },
          required: ['projectName', 'demUrl', 'dsmUrl', 'reasoning'],
        },
      },
    });

    const jsonText = response.text.trim();
    return JSON.parse(jsonText) as LidarData;

  } catch (error) {
    console.error("Error calling Gemini API:", error);
    throw new Error("Failed to retrieve LiDAR data from Gemini. The model may be unable to find data for this specific location.");
  }
}