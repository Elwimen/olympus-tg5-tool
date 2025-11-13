#!/usr/bin/env python3
"""
A-GPS Data Downloader

Downloads A-GPS assistance data from alternative sources
The original Olympus server (agps.ibonthenet.com) is no longer available
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import requests


@dataclass
class AgpsSource:
    """A-GPS data source configuration"""
    name: str
    url: str
    description: str


class AgpsDownloader:
    """
    A-GPS data downloader

    Since the original Olympus A-GPS server is down, this provides
    alternative sources for A-GPS data compatible with MediaTek GPS chips
    """

    SOURCES = {
        'mtk': AgpsSource(
            name="MediaTek EPO",
            url="https://wepodownload.mediatek.com/EPO_GR_3_1.DAT",
            description="MediaTek Extended Prediction Orbit data (7 days)"
        ),
        'mtk_30d': AgpsSource(
            name="MediaTek EPO (30 day)",
            url="https://wepodownload.mediatek.com/EPO_GPS_3_1.DAT",
            description="MediaTek EPO data with 30-day prediction"
        ),
    }

    def __init__(self, cache_dir: Optional[Path] = None):
        self.cache_dir = cache_dir or Path.cwd() / "agps_cache"
        self.cache_dir.mkdir(exist_ok=True)

    def download(self, source: str = 'mtk', force: bool = False) -> Optional[bytes]:
        """
        Download A-GPS data from specified source

        Args:
            source: Source identifier ('mtk' or 'mtk_30d')
            force: Force re-download even if cached

        Returns:
            A-GPS data as bytes, or None on failure
        """
        if source not in self.SOURCES:
            print(f"Unknown source: {source}")
            print(f"Available sources: {', '.join(self.SOURCES.keys())}")
            return None

        src = self.SOURCES[source]
        cache_file = self.cache_dir / f"{source}.dat"

        if cache_file.exists() and not force:
            print(f"Using cached A-GPS data: {cache_file}")
            return cache_file.read_bytes()

        print(f"Downloading A-GPS data from {src.name}...")
        print(f"URL: {src.url}")

        try:
            response = requests.get(src.url, timeout=30)
            response.raise_for_status()

            data = response.content
            print(f"Downloaded {len(data)} bytes")

            cache_file.write_bytes(data)
            print(f"Cached to: {cache_file}")

            return data

        except requests.exceptions.RequestException as e:
            print(f"Error downloading A-GPS data: {e}")
            return None

    def list_sources(self):
        """List available A-GPS data sources"""
        print("Available A-GPS data sources:\n")
        for key, source in self.SOURCES.items():
            print(f"  {key}:")
            print(f"    Name: {source.name}")
            print(f"    URL: {source.url}")
            print(f"    Description: {source.description}")
            print()

    def get_cached_data(self, source: str = 'mtk') -> Optional[bytes]:
        """Get cached A-GPS data if available"""
        cache_file = self.cache_dir / f"{source}.dat"
        if cache_file.exists():
            return cache_file.read_bytes()
        return None


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Download A-GPS assistance data")
    parser.add_argument(
        '--source',
        default='mtk',
        choices=list(AgpsDownloader.SOURCES.keys()),
        help='A-GPS data source'
    )
    parser.add_argument(
        '--list',
        action='store_true',
        help='List available sources'
    )
    parser.add_argument(
        '--force',
        action='store_true',
        help='Force re-download'
    )

    args = parser.parse_args()

    downloader = AgpsDownloader()

    if args.list:
        downloader.list_sources()
    else:
        data = downloader.download(args.source, force=args.force)
        if data:
            print(f"\nSuccess! Downloaded {len(data)} bytes")
        else:
            print("\nFailed to download A-GPS data")
            exit(1)