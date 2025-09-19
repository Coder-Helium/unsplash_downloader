#!/usr/bin/env python3
"""
Unsplash Image Scraper
Built based on provided curl requests and response data
"""

import requests
import json
import os
import time
import urllib.parse
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('unsplash_scraper.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class UnsplashScraper:
    """Unsplash Image Scraper Class"""
    
    def __init__(self, output_dir: str = None, save_metadata: bool = False, max_workers: int = 8):
        """
        Initialize the scraper
        
        Args:
            output_dir: Image download directory (if None, will prompt user)
            save_metadata: Whether to save image metadata JSON files
            max_workers: Maximum number of concurrent download threads
        """
        # Get output directory from user input if not provided
        if output_dir is None:
            output_dir = input("Enter output directory (default: downloads): ").strip() or "downloads"
        
        self.output_dir = Path(output_dir)
        # Create output directory, including parent directories if they don't exist
        try:
            self.output_dir.mkdir(parents=True, exist_ok=True)
        except (OSError, PermissionError) as e:
            # If specified directory creation fails, use downloads in current directory
            logger.warning(f"Cannot create directory {output_dir}: {e}")
            self.output_dir = Path("downloads")
            self.output_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Using default directory: {self.output_dir.absolute()}")
            
        self.save_metadata = save_metadata
        self.max_workers = max_workers
        
        # Set request headers (based on provided curl command)
        self.headers = {
            'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'accept-language': 'zh-CN,zh;q=0.9',
            'cache-control': 'max-age=0',
            'priority': 'u=0, i',
            'sec-ch-ua': '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"macOS"',
            'sec-fetch-dest': 'document',
            'sec-fetch-mode': 'navigate',
            'sec-fetch-site': 'none',
            'sec-fetch-user': '?1',
            'upgrade-insecure-requests': '1',
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
        }
        
        # Optional cookies for requests
        self.cookies = {
            'xp-ad-balancing-template': 'control',
            'require_cookie_consent': 'false',
            'xp-search-hybrid-v3': 'variant_a'
        }
        
        # Create session to maintain connections
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.session.cookies.update(self.cookies)
        
        # Optimize connection pool settings
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=20,  # Connection pool size
            pool_maxsize=20,      # Maximum connections
            max_retries=3         # Retry attempts
        )
        self.session.mount('http://', adapter)
        self.session.mount('https://', adapter)
        
        # Request delay (seconds) - reduced for better efficiency
        self.delay = 0.1
        
        # Thread lock for safe logging
        self.print_lock = threading.Lock()
        
    def get_topic_photos(self, topic: str = "nature", page: int = 1, per_page: int = 10) -> Optional[List[Dict]]:
        """
        Get photos list for specified topic
        
        Args:
            topic: Topic name (e.g., nature, travel, architecture, etc.)
            page: Page number
            per_page: Number of photos per page
            
        Returns:
            List of photo data, None if failed
        """
        url = f"https://unsplash.com/napi/topics/{topic}/photos"
        params = {
            'page': page,
            'per_page': per_page
        }
        
        try:
            logger.info(f"Getting page {page} photos for topic {topic}...")
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            photos = response.json()
            logger.info(f"Successfully retrieved {len(photos)} photos information")
            return photos
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing failed: {e}")
            return None
            
    def get_latest_photos(self, page: int = 1, per_page: int = 12) -> Optional[List[Dict]]:
        """
        Get latest uploaded photos list (no topic restriction)
        
        Args:
            page: Page number
            per_page: Number of photos per page
            
        Returns:
            List of photo data, None if failed
        """
        url = "https://unsplash.com/napi/photos"
        params = {
            'page': page,
            'per_page': per_page
        }
        
        try:
            logger.info(f"Getting page {page} of latest photos...")
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            photos = response.json()
            logger.info(f"Successfully retrieved {len(photos)} latest photos information")
            return photos
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing failed: {e}")
            return None
            
    def download_image(self, photo_data: Dict, quality: str = "regular") -> bool:
        """
        Download single image
        
        Args:
            photo_data: Photo data dictionary
            quality: Image quality (raw, full, regular, small, thumb)
            
        Returns:
            True if download successful, False if failed
        """
        try:
            # Get image information
            photo_id = photo_data.get('id', 'unknown')
            alt_description = photo_data.get('alt_description', 'untitled')
            urls = photo_data.get('urls', {})
            user_info = photo_data.get('user', {})
            photographer = user_info.get('name', 'unknown')
            
            # Get image URL for specified quality
            image_url = urls.get(quality)
            if not image_url:
                logger.warning(f"Photo {photo_id} has no {quality} quality URL")
                return False
            
            # Generate filename (sanitized)
            safe_description = "".join(c for c in alt_description if c.isalnum() or c in (' ', '-', '_')).strip()
            safe_description = safe_description[:50]  # Limit length
            filename = f"{photo_id}_{safe_description}_{photographer}.jpg"
            filepath = self.output_dir / filename
            
            # Check if file already exists
            if filepath.exists():
                logger.info(f"File already exists, skipping: {filename}")
                return True
                
            # Download image
            logger.info(f"Downloading: {filename}")
            img_response = self.session.get(image_url, timeout=60)
            img_response.raise_for_status()
            
            # Save image
            with open(filepath, 'wb') as f:
                f.write(img_response.content)
                
            # Save image metadata (optional)
            if self.save_metadata:
                metadata_file = filepath.with_suffix('.json')
                with open(metadata_file, 'w', encoding='utf-8') as f:
                    json.dump(photo_data, f, ensure_ascii=False, indent=2)
                
            logger.info(f"Download completed: {filename} ({len(img_response.content)} bytes)")
            return True
            
        except Exception as e:
            logger.error(f"Failed to download photo {photo_id}: {e}")
            return False
            
    def download_image_fast(self, photo_data: Dict, quality: str = "regular") -> Tuple[bool, str]:
        """
        Fast download single image (for concurrent use)
        
        Args:
            photo_data: Photo data dictionary
            quality: Image quality
            
        Returns:
            (success status, filename)
        """
        try:
            # Get image information
            photo_id = photo_data.get('id', 'unknown')
            alt_description = photo_data.get('alt_description', 'untitled')
            urls = photo_data.get('urls', {})
            user_info = photo_data.get('user', {})
            photographer = user_info.get('name', 'unknown')
            
            # Get image URL for specified quality
            image_url = urls.get(quality)
            if not image_url:
                with self.print_lock:
                    logger.warning(f"Photo {photo_id} has no {quality} quality URL")
                return False, ""
            
            # Generate filename (sanitized)
            safe_description = "".join(c for c in alt_description if c.isalnum() or c in (' ', '-', '_')).strip()
            safe_description = safe_description[:50]  # Limit length
            filename = f"{photo_id}_{safe_description}_{photographer}.jpg"
            filepath = self.output_dir / filename
            
            # Check if file already exists
            if filepath.exists():
                with self.print_lock:
                    logger.info(f"File already exists, skipping: {filename}")
                return True, filename
                
            # Download image (with shorter timeout)
            img_response = self.session.get(image_url, timeout=30, stream=True)
            img_response.raise_for_status()
            
            # Save image
            with open(filepath, 'wb') as f:
                for chunk in img_response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        
            # Save image metadata (optional)
            if self.save_metadata:
                metadata_file = filepath.with_suffix('.json')
                with open(metadata_file, 'w', encoding='utf-8') as f:
                    json.dump(photo_data, f, ensure_ascii=False, indent=2)
                    
            with self.print_lock:
                logger.info(f"Download completed: {filename} ({img_response.headers.get('content-length', 'unknown')} bytes)")
            return True, filename
            
        except Exception as e:
            with self.print_lock:
                logger.error(f"Failed to download photo {photo_id}: {e}")
            return False, ""
            
    def download_images_batch(self, photos: List[Dict], quality: str = "regular") -> Tuple[int, int]:
        """
        Batch concurrent image download
        
        Args:
            photos: List of photo data
            quality: Image quality
            
        Returns:
            (success count, failed count)
        """
        if not photos:
            return 0, 0
            
        success_count = 0
        failed_count = 0
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all download tasks
            future_to_photo = {
                executor.submit(self.download_image_fast, photo, quality): photo 
                for photo in photos
            }
            
            # Process completed tasks
            for future in as_completed(future_to_photo):
                success, filename = future.result()
                if success:
                    success_count += 1
                else:
                    failed_count += 1
                    
        return success_count, failed_count
            
    def scrape_topic(self, topic: str = "nature", max_pages: int = 5, per_page: int = 10, quality: str = "regular", start_page: int = 1):
        """
        Scrape all photos for specified topic
        
        Args:
            topic: Topic name
            max_pages: Maximum pages to scrape (or end page if start_page > 1)
            per_page: Photos per page
            quality: Image quality
            start_page: Starting page number (default: 1)
        """
        # Determine the actual page range
        if start_page > 1:
            end_page = max_pages  # max_pages is treated as end_page when start_page is specified
            actual_pages = end_page - start_page + 1
            logger.info(f"Starting to scrape {topic} topic photos, pages {start_page}-{end_page} ({actual_pages} pages), {per_page} photos per page")
        else:
            end_page = max_pages
            logger.info(f"Starting to scrape {topic} topic photos, pages 1-{max_pages} ({max_pages} pages), {per_page} photos per page")
        
        total_downloaded = 0
        total_failed = 0
        
        for page in range(start_page, end_page + 1):
            # Get photos list
            photos = self.get_topic_photos(topic, page, per_page)
            if not photos:
                logger.warning(f"Page {page} failed to retrieve, skipping")
                continue
                
            if not photos:  # Empty list, might have reached the end
                logger.info(f"Page {page} has no more photos, ending scrape")
                break
                
            # Batch concurrent download photos
            logger.info(f"Starting concurrent download of {len(photos)} photos from page {page}...")
            page_success, page_failed = self.download_images_batch(photos, quality)
            total_downloaded += page_success
            total_failed += page_failed
            
            logger.info(f"Page {page} completed, success: {page_success}, failed: {page_failed}")
            
            # Page interval
            time.sleep(self.delay * 2)
            
        logger.info(f"Scraping completed! Total downloaded: {total_downloaded} photos, failed: {total_failed}")
        
    def scrape_latest(self, max_pages: int = 5, per_page: int = 12, quality: str = "regular", start_page: int = 1):
        """
        Scrape latest uploaded photos (no topic restriction)
        
        Args:
            max_pages: Maximum pages to scrape (or end page if start_page > 1)
            per_page: Photos per page
            quality: Image quality
            start_page: Starting page number (default: 1)
        """
        # Determine the actual page range
        if start_page > 1:
            end_page = max_pages  # max_pages is treated as end_page when start_page is specified
            actual_pages = end_page - start_page + 1
            logger.info(f"Starting to scrape latest photos, pages {start_page}-{end_page} ({actual_pages} pages), {per_page} photos per page")
        else:
            end_page = max_pages
            logger.info(f"Starting to scrape latest photos, pages 1-{max_pages} ({max_pages} pages), {per_page} photos per page")
        
        # Create dedicated directory for latest photos
        latest_dir = self.output_dir / "latest_photos"
        latest_dir.mkdir(exist_ok=True)
        original_output_dir = self.output_dir
        self.output_dir = latest_dir
        
        total_downloaded = 0
        total_failed = 0
        
        try:
            for page in range(start_page, end_page + 1):
                # Get photos list
                photos = self.get_latest_photos(page, per_page)
                if not photos:
                    logger.warning(f"Page {page} failed to retrieve, skipping")
                    continue
                    
                if not photos:  # Empty list, might have reached the end
                    logger.info(f"Page {page} has no more photos, ending scrape")
                    break
                    
                # Batch concurrent download photos
                logger.info(f"Starting concurrent download of {len(photos)} latest photos from page {page}...")
                page_success, page_failed = self.download_images_batch(photos, quality)
                total_downloaded += page_success
                total_failed += page_failed
                
                logger.info(f"Page {page} completed, success: {page_success}, failed: {page_failed}")
                
                # Page interval
                time.sleep(self.delay * 2)
                
        finally:
            self.output_dir = original_output_dir
            
        logger.info(f"Latest photos scraping completed! Total downloaded: {total_downloaded} photos, failed: {total_failed}")
        
    def search_photos(self, query: str, page: int = 1, per_page: int = 10) -> Optional[List[Dict]]:
        """
        Search photos
        
        Args:
            query: Search keywords
            page: Page number
            per_page: Photos per page
            
        Returns:
            List of search results
        """
        url = "https://unsplash.com/napi/search/photos"
        params = {
            'query': query,
            'page': page,
            'per_page': per_page
        }
        
        try:
            logger.info(f"Searching for '{query}'...")
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            photos = data.get('results', [])
            logger.info(f"Found {len(photos)} photos")
            return photos
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Search request failed: {e}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"Search result parsing failed: {e}")
            return None
            
    def scrape_search(self, query: str, max_pages: int = 5, per_page: int = 10, quality: str = "regular", start_page: int = 1):
        """
        Scrape search result photos
        
        Args:
            query: Search keywords
            max_pages: Maximum pages (or end page if start_page > 1)
            per_page: Photos per page
            quality: Image quality
            start_page: Starting page number (default: 1)
        """
        # Determine the actual page range
        if start_page > 1:
            end_page = max_pages  # max_pages is treated as end_page when start_page is specified
            actual_pages = end_page - start_page + 1
            logger.info(f"Starting to search and download photos related to '{query}', pages {start_page}-{end_page} ({actual_pages} pages)")
        else:
            end_page = max_pages
            logger.info(f"Starting to search and download photos related to '{query}', pages 1-{max_pages} ({max_pages} pages)")
        
        # Create dedicated directory for search results
        search_dir = self.output_dir / f"search_{query.replace(' ', '_')}"
        search_dir.mkdir(exist_ok=True)
        original_output_dir = self.output_dir
        self.output_dir = search_dir
        
        total_downloaded = 0
        total_failed = 0
        
        try:
            for page in range(start_page, end_page + 1):
                photos = self.search_photos(query, page, per_page)
                if not photos:
                    continue
                    
                # Batch concurrent download photos
                logger.info(f"Starting concurrent download of {len(photos)} search result photos from page {page}...")
                page_success, page_failed = self.download_images_batch(photos, quality)
                total_downloaded += page_success
                total_failed += page_failed
                
                logger.info(f"Search result page {page} completed, success: {page_success}, failed: {page_failed}")
                    
                time.sleep(self.delay * 2)
                
        finally:
            self.output_dir = original_output_dir
            
        logger.info(f"Search scraping completed! Total downloaded: {total_downloaded} photos, failed: {total_failed}")


def parse_page_range(page_input: str) -> Tuple[int, int]:
    """
    Parse page range input
    
    Args:
        page_input: User input for page range (e.g., "5", "10-20", "100-200")
        
    Returns:
        (start_page, end_page) tuple
    """
    page_input = page_input.strip()
    
    if '-' in page_input:
        # Range format: "start-end"
        try:
            start_str, end_str = page_input.split('-', 1)
            start_page = int(start_str.strip())
            end_page = int(end_str.strip())
            
            if start_page > end_page:
                start_page, end_page = end_page, start_page  # Swap if reversed
                
            return start_page, end_page
        except ValueError:
            raise ValueError(f"Invalid page range format: {page_input}. Use format like '10-20'")
    else:
        # Single page or max pages
        try:
            pages = int(page_input)
            return 1, pages  # From page 1 to specified page
        except ValueError:
            raise ValueError(f"Invalid page number: {page_input}")


def main():
    """Main function"""
    print("=== Unsplash Image Scraper ===")
    print("1. Scrape topic photos")
    print("2. Search keyword photos")
    print("3. Scrape latest photos (no topic restriction)")
    
    choice = input("Please select function (1/2/3): ").strip()
    
    # Ask whether to save metadata
    save_json = input("Save image metadata JSON files? (y/N): ").strip().lower()
    save_metadata = save_json in ['y', 'yes', '是', '1']
    
    # Ask for concurrent workers
    try:
        max_workers = int(input("Enter concurrent download threads (default: 8, recommended: 4-16): ").strip() or "8")
        max_workers = max(1, min(max_workers, 32))  # Limit between 1-32
    except ValueError:
        max_workers = 8
    
    # Create scraper instance
    scraper = UnsplashScraper(save_metadata=save_metadata, max_workers=max_workers)
    
    print(f"Configuration:")
    print(f"- Save metadata: {'Yes' if save_metadata else 'No'}")
    print(f"- Concurrent threads: {max_workers}")
    print(f"- Output directory: {scraper.output_dir}")
    print()
    
    if choice == "1":
        # Scrape topic photos
        print("\nAvailable topics: nature, travel, architecture, food, animals, etc.")
        topic = input("Enter topic name (default: nature): ").strip() or "nature"
        
        try:
            page_range_input = input("Enter page range (e.g., '5' for 1-5, '10-20' for 10-20, default: '3'): ").strip() or "3"
            start_page, end_page = parse_page_range(page_range_input)
            per_page = int(input("Enter photos per page (default: 10): ").strip() or "10")
        except ValueError as e:
            print(f"Error: {e}")
            print("Using default: pages 1-3")
            start_page, end_page, per_page = 1, 3, 10
            
        quality = input("Enter image quality [raw/full/regular/small/thumb] (default: regular): ").strip() or "regular"
        
        scraper.scrape_topic(topic, end_page, per_page, quality, start_page)
        
    elif choice == "2":
        # Search photos
        query = input("Enter search keywords: ").strip()
        if not query:
            print("Search keywords cannot be empty!")
            return
            
        try:
            page_range_input = input("Enter page range (e.g., '5' for 1-5, '10-20' for 10-20, default: '3'): ").strip() or "3"
            start_page, end_page = parse_page_range(page_range_input)
            per_page = int(input("Enter photos per page (default: 10): ").strip() or "10")
        except ValueError as e:
            print(f"Error: {e}")
            print("Using default: pages 1-3")
            start_page, end_page, per_page = 1, 3, 10
            
        quality = input("Enter image quality [raw/full/regular/small/thumb] (default: regular): ").strip() or "regular"
        
        scraper.scrape_search(query, end_page, per_page, quality, start_page)
        
    elif choice == "3":
        # Scrape latest photos
        try:
            page_range_input = input("Enter page range (e.g., '5' for 1-5, '100-200' for 100-200, default: '3'): ").strip() or "3"
            start_page, end_page = parse_page_range(page_range_input)
            per_page = int(input("Enter photos per page (default: 12): ").strip() or "12")
        except ValueError as e:
            print(f"Error: {e}")
            print("Using default: pages 1-3")
            start_page, end_page, per_page = 1, 3, 12
            
        quality = input("Enter image quality [raw/full/regular/small/thumb] (default: regular): ").strip() or "regular"
        
        scraper.scrape_latest(end_page, per_page, quality, start_page)
        
    else:
        print("Invalid selection!")


if __name__ == "__main__":
    main()
