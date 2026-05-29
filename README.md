# 🔗 Flask Smart URL Shortener & Analytics Platform

A high-performance URL shortener built with Flask, demonstrating best practices in micro-framework architecture, caching, rate limiting, and analytics.

## Features

- **App Factory Pattern**: Clean, modular structure using Flask Blueprints.
- **URL Shortening**: Generates unique shortcodes with optional custom aliases.
- **QR Code Generation**: Automatically creates base64 QR codes for every shortened link using `qrcode` and `Pillow`.
- **In-Depth Analytics**: 
  - Tracks every click with IP, Referer, and User-Agent.
  - Automatically categorizes devices (Mobile, Desktop, Tablet, Bot) and Browsers.
  - Aggregates daily time series data and peak hour metrics.
- **Advanced Caching**: Redis caching for heavily accessed short links and analytics endpoints to minimize database load.
- **Rate Limiting**: Protects endpoints (e.g., `/register`, `/shorten`) from abuse using `flask-limiter` backed by Redis.
- **JWT Authentication**: Secure API access with access and refresh tokens via `flask-jwt-extended`.

## Architecture

- **Flask**: Core framework.
- **SQLAlchemy (PostgreSQL)**: ORM for Users, URLs, and Clicks.
- **Redis**: Rate limiting, caching.
- **Docker Compose**: Infrastructure.

## Quick Start

### 1. Start Infrastructure

```bash
docker-compose up -d
```
*(Starts PostgreSQL on `5432` and Redis on `6379`)*

### 2. Setup Environment

```bash
uv venv
.venv\Scripts\activate
uv pip install -r requirements.txt
```

### 3. Initialize Database

```bash
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```
*(Ensure `FLASK_APP=run.py` is set if required by your shell)*

### 4. Run Server

```bash
python run.py
```
*(Runs on `http://localhost:5000`)*

## Core Endpoints

### Auth (Prefix: `/api/auth`)
- `POST /register`
- `POST /login`
- `GET /me`

### URLs (Prefix: `/api/urls`)
- `POST /shorten` (Auth optional)
- `GET /` (List user's URLs)
- `GET /<shortcode>` (URL info)
- `GET /<shortcode>/qr` (Get QR code)

### Analytics (Prefix: `/api/analytics`)
- `GET /dashboard` (Aggregated stats)
- `GET /<shortcode>/clicks` (Paginated click history)
- `GET /<shortcode>/stats` (Rich analytics: device, browser, time-series)

### Redirect
- `GET /<shortcode>` (Redirects to original URL and tracks the click)
