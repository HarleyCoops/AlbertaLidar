
import { GoogleGenAI, Type } from "@google/genai";
import type { LatLngLiteral, LidarData } from '../types';

export async function findLidarFile(coords: LatLngLiteral): Promise<LidarData> {
  const ai = new GoogleGenAI({ apiKey: process.env.API_KEY as string });
  
  const prompt = `
You are a Senior GIS Architect specializing in Natural Resources Canada (NRCAN) Open Data.
Locate the specific High Resolution Digital Elevation Model (HRDEM) and Digital Surface Model (DSM) files for these exact coordinates in Alberta.

QUERY COORDINATES:
Latitude: ${coords.lat}
Longitude: ${coords.lng}

ARCHIVE SCHEMA:
1. Root Access: https://ftp.maps.canada.ca/pub/nrcan_rncan/elevation/hrdem_mnhrs/
2. Pattern: Search within project folders (e.g., /hrdem-ab-fort-mcmurray-2018/, /hrdem-ab-calgary-2018/)
3. File Type: You MUST find the 1m or 2m resolution .tif tiles.
4. Naming: Look for files containing 'dem' and 'dsm' within the /1m/ or /2m/ subdirectories of the project.

CRITICAL CONSTRAINTS:
- Return ONLY valid HTTPS links starting with https://ftp.maps.canada.ca/
- Prioritize the most recent acquisition year available for the tile.
- Do NOT hallucinate links. If a tile is not clearly identifiable, suggest the nearest available project area.

RESPONSE FORMAT (JSON):
{
  "projectName": "The official NRCAN project designation",
  "demUrl": "Direct HTTPS link to the DEM .tif file",
  "dsmUrl": "Direct HTTPS link to the DSM .tif file",
  "reasoning": "Explain exactly which project area this tile belongs to and its resolution (1m/2m)."
}
`;

  try {
    const response = await ai.models.generateContent({
      model: 'gemini-3-pro-preview',
      contents: prompt,
      config: {
        responseMimeType: 'application/json',
        responseSchema: {
          type: Type.OBJECT,
          properties: {
            projectName: { type: Type.STRING },
            demUrl: { type: Type.STRING },
            dsmUrl: { type: Type.STRING },
            reasoning: { type: Type.STRING }
          },
          required: ['projectName', 'demUrl', 'dsmUrl', 'reasoning'],
        },
      },
    });

    const jsonText = response.text.trim();
    const data = JSON.parse(jsonText);
    
    // Ensure links are absolute and use HTTPS
    const validateLink = (url: string) => {
        if (!url || !url.startsWith('http')) return '';
        // Some models might return ftp://, convert to https://
        return url.replace('ftp://', 'https://');
    };

    data.demUrl = validateLink(data.demUrl);
    data.dsmUrl = validateLink(data.dsmUrl);

    if (!data.demUrl && !data.dsmUrl) {
      throw new Error("No specific LiDAR datasets were found for this exact point in the archive.");
    }

    return data as LidarData;
  } catch (error) {
    console.error("LiDAR Indexing Error:", error);
    throw new Error("LiDAR tile could not be indexed for this location. Alberta coverage is nearly 100% in populated areas, but remote wilderness may lack high-res 1m coverage.");
  }
}
