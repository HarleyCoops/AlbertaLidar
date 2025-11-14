<div align="center">
<img width="1200" height="475" alt="GHBanner" src="https://github.com/user-attachments/assets/0aa67016-6eaf-458a-adb2-6e31a0763ed6" />
</div>

# Alberta LiDAR Finder

An AI-powered tool to find and download high-resolution LiDAR files for any location in Alberta, Canada. Simply drop a pin on the map and get direct links to Digital Elevation Model (DEM) and Digital Surface Model (DSM) data from Natural Resources Canada's public archives.

## Features

- 🗺️ **Interactive Map**: Click anywhere in Alberta to select a location
- 🤖 **AI-Powered Search**: Uses Google Gemini to intelligently match coordinates to LiDAR datasets
- 📊 **High-Resolution Data**: Access to Natural Resources Canada's HRDEM LiDAR archives
- 📥 **Direct Downloads**: Get FTP paths for DEM and DSM files
- 🎨 **Dark Mode UI**: Clean, modern interface optimized for GIS workflows

## Prerequisites

- **Node.js** (v18 or higher recommended)
- **Google Gemini API Key** - Get one at [Google AI Studio](https://aistudio.google.com/app/apikey)
- **Google Maps API Key** - Get one at [Google Cloud Console](https://console.cloud.google.com/google/maps-apis)
  - ⚠️ **Important**: Make sure to enable the **"Maps JavaScript API"** for your project

## Setup Instructions

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd AlbertaLidar
   ```

2. **Install dependencies**
   ```bash
   npm install
   ```

3. **Configure environment variables**

   Copy the example environment file:
   ```bash
   cp .env.example .env.local
   ```

   Then edit `.env.local` and add your API keys:
   ```
   GEMINI_API_KEY=your_gemini_api_key_here
   REACT_APP_GOOGLE_MAPS_API_KEY=your_google_maps_api_key_here
   ```

4. **Run the development server**
   ```bash
   npm run dev
   ```

   The app will be available at `http://localhost:3000`

## Building for Production

```bash
npm run build
```

The production-ready files will be in the `dist` directory.

## How It Works

1. **Select a Location**: Click anywhere on the Alberta map to drop a pin
2. **AI Analysis**: The coordinates are sent to Google Gemini with context about Natural Resources Canada's LiDAR data structure
3. **Dataset Matching**: Gemini analyzes the location and identifies the most appropriate HRDEM dataset
4. **Download Instructions**: Receive FTP paths and instructions to download DEM and DSM files

## Data Source

All LiDAR data is sourced from Natural Resources Canada's High Resolution Digital Elevation Model (HRDEM) archives:
- 📚 [More Information](https://natural-resources.canada.ca/science-data/data-analysis/geospatial-data-tools-services/new-lidar-derived-data-available-open-maps)
- 📁 [FTP Server](https://ftp.maps.canada.ca/pub/nrcan_rncan/elevation/hrdem_mnhrs/)

## Tech Stack

- **React 19** with TypeScript
- **Vite** for fast development and building
- **Tailwind CSS** for styling
- **Google Maps API** for interactive mapping
- **Google Gemini AI** for intelligent dataset matching

## Troubleshooting

### Map doesn't load
- Verify that `REACT_APP_GOOGLE_MAPS_API_KEY` is set correctly in `.env.local`
- Check that "Maps JavaScript API" is enabled in your Google Cloud Console
- Ensure your API key restrictions allow requests from `localhost:3000`

### No LiDAR data found
- Make sure the selected location is within Alberta, Canada
- Verify that `GEMINI_API_KEY` is set correctly in `.env.local`
- Some remote areas may not have LiDAR coverage

## License

This project is for educational and research purposes.
