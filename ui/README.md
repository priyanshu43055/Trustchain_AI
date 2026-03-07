# TrustChain UI

React-based web interface for TrustChain product verification.

## Setup

1. Install dependencies:

```bash
npm install
```

2. Create `.env` file from `.env.example`:

```bash
cp .env.example .env
```

3. Update `.env` with your API Gateway URL and API key

## Development

Run the development server:

```bash
npm start
```

The app will open at http://localhost:3000

## Build

Create production build:

```bash
npm run build
```

## Features

- URL input for product verification
- Language selector (English/Hindi)
- Real-time verification status
- Visual risk indicators (red/yellow/green)
- Product and seller trust scores
- Red flags and recommendations
- Responsive design

## Environment Variables

- `REACT_APP_API_URL`: API Gateway endpoint URL
- `REACT_APP_API_KEY`: API key for authentication
