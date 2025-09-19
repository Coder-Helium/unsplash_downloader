# Unsplash Image Scraper

A comprehensive Unsplash image scraper with support for topic-based scraping, keyword search, and high-quality image downloads.

## ✨ Features

- 🎯 **Topic Scraping**: Support for nature, travel, architecture, and many other topics
- 🔍 **Keyword Search**: Search and download images based on keywords
- 🆕 **Latest Photos**: Scrape the latest uploaded photos (no topic restriction)
- 📄 **Page Range Selection**: Download specific page ranges (e.g., pages 100-200)
- 🖼️ **Multiple Qualities**: Support for raw, full, regular, small, thumb quality levels
- 📝 **Optional Metadata**: Choose whether to save detailed image information (author, description, etc.)
- ⚡ **Concurrent Downloads**: High-speed parallel downloading with configurable thread count
- 📊 **Detailed Logging**: Comprehensive download logs with file and console output
- 🛡️ **Error Handling**: Robust exception handling and retry mechanisms
- 📁 **Smart Naming**: Intelligent file naming based on image ID, description, and author
- 🌍 **English Interface**: Fully English user interface and documentation

## 📦 Installation

```bash
pip install -r requirements.txt
```

## 🚀 Usage

### 1. Interactive Mode

```bash
python unsplash_scraper.py
```

The scraper will guide you through:
- Function selection (topic/search/latest photos)
- Output directory configuration
- Metadata saving preferences
- Concurrent thread count setting
- Page range selection
- Quality preferences

**Example interaction:**
```
=== Unsplash Image Scraper ===
1. Scrape topic photos
2. Search keyword photos  
3. Scrape latest photos (no topic restriction)

Please select function (1/2/3): 3
Enter output directory (default: downloads): my_photos
Save image metadata JSON files? (y/N): n
Enter concurrent download threads (default: 8, recommended: 4-16): 12
Enter page range (e.g., '5' for 1-5, '100-200' for 100-200, default: '3'): 100-200
Enter photos per page (default: 12): 12
Enter image quality [raw/full/regular/small/thumb] (default: regular): regular
```

### 2. Programming Interface

```python
from unsplash_scraper import UnsplashScraper

# Create scraper instance with custom settings
scraper = UnsplashScraper(
    output_dir="my_images", 
    save_metadata=False,    # Don't save JSON metadata
    max_workers=16          # Use 16 concurrent threads
)

# Scrape nature topic photos (pages 1-5)
scraper.scrape_topic(
    topic="nature",
    max_pages=5,
    per_page=10,
    quality="regular"
)

# Scrape specific page range (pages 100-200)
scraper.scrape_topic(
    topic="travel",
    max_pages=200,          # End page
    per_page=12,
    quality="regular",
    start_page=100          # Start page
)

# Search for photos
scraper.scrape_search(
    query="mountain sunset",
    max_pages=10,
    per_page=20,
    quality="regular"
)

# Scrape latest photos with page range
scraper.scrape_latest(
    max_pages=50,           # End page  
    per_page=12,
    quality="regular",
    start_page=20           # Start page
)
```

## 📄 Page Range Selection

The scraper supports flexible page range selection:

- **Single number**: `"5"` → Download pages 1-5 (5 pages)
- **Range format**: `"10-20"` → Download pages 10-20 (11 pages)  
- **Large ranges**: `"100-200"` → Download pages 100-200 (101 pages)
- **Auto-swap**: `"200-100"` → Automatically corrected to 100-200

This is particularly useful for:
- Resuming interrupted downloads
- Downloading specific sections of large datasets
- Avoiding rate limits by splitting large jobs

## 🎨 Available Topics

Common topics include:
- `nature` - Natural landscapes
- `travel` - Travel photography
- `architecture` - Buildings and structures
- `food` - Food photography
- `animals` - Animal photos
- `people` - Portrait photography
- `technology` - Tech-related images
- `business` - Business and office
- `fashion` - Fashion photography
- `sports` - Sports photography

## 🖼️ Image Quality Options

- `raw` - Original size (highest quality, largest files)
- `full` - Full size (high quality)
- `regular` - Regular size (recommended, balanced quality and size)
- `small` - Small size (faster downloads)
- `thumb` - Thumbnail (smallest files)

## 📁 Output Structure

```
downloads/
├── photoID_description_author.jpg        # Downloaded image files
├── photoID_description_author.json       # Image metadata (optional)
├── latest_photos/                        # Latest photos directory
│   ├── image files...
│   └── metadata files... (optional)
├── search_keywords/                      # Search results directory
│   ├── image files...
│   └── metadata files... (optional)
└── unsplash_scraper.log                 # Runtime logs
```

## ⚙️ Configuration Options

### Concurrent Downloads

Configure the number of parallel download threads:

```python
# High performance setup
scraper = UnsplashScraper(max_workers=16)

# Conservative setup
scraper = UnsplashScraper(max_workers=4)
```

### Request Delays

Adjust request intervals to avoid rate limiting:

```python
scraper = UnsplashScraper()
scraper.delay = 0.5  # 500ms delay between requests
```

### Output Directory

```python
# Prompt user for directory
scraper = UnsplashScraper()  # Will ask for input

# Specify directory directly
scraper = UnsplashScraper(output_dir="/path/to/photos")
```

## 📊 Performance Features

- **Concurrent Downloads**: Up to 32 parallel download threads
- **Connection Pooling**: Reuse HTTP connections for efficiency
- **Stream Downloads**: Memory-efficient large file handling
- **Smart Retries**: Automatic retry on network failures
- **Progress Tracking**: Real-time download progress and statistics

**Performance comparison:**
- Sequential downloads: ~30-60 seconds for 10 images
- Concurrent downloads (8 threads): ~5-15 seconds for 10 images
- **Speed improvement: 3-5x faster!**

## 📝 Metadata Information (Optional)

When metadata saving is enabled, each image gets a corresponding JSON file containing:
- Basic image info (ID, dimensions, color, etc.)
- Author information (name, social accounts, etc.)
- Image description and tags
- Various size URL links
- Like and collection counts

## 🔧 Advanced Usage

### High-Performance Batch Processing

```python
# Setup for maximum speed
scraper = UnsplashScraper(
    output_dir="batch_download",
    save_metadata=False,     # Skip JSON for speed
    max_workers=16           # Maximum parallelism
)
scraper.delay = 0.05        # Minimal delay

# Download large page ranges efficiently
scraper.scrape_latest(
    max_pages=1000,         # End page
    per_page=20,            # More photos per request
    quality="small",        # Smaller files = faster
    start_page=500          # Start page
)
```

### Error Recovery

```python
# The scraper automatically handles:
# - Network timeouts and retries
# - File permission errors
# - Invalid JSON responses
# - Missing image URLs
# - Disk space issues
```

## ⚠️ Important Notes

1. **Usage Limits**: Please comply with Unsplash's terms of service and API limits
2. **Network Stability**: Recommended to use on stable network connections
3. **Storage Space**: High-quality images are large; ensure sufficient disk space
4. **Request Frequency**: Built-in delays prevent excessive requests
5. **Copyright**: Respect copyright and licensing terms for downloaded images
6. **Rate Limiting**: Use reasonable concurrent thread counts to avoid blocking

## 🐛 Error Handling

The scraper includes comprehensive error handling:
- Network request failures are automatically logged
- Existing files are automatically skipped
- JSON parsing errors are recorded with details
- All errors are logged to the log file
- Graceful handling of interrupted downloads

## 📋 Log Files

Runtime generates `unsplash_scraper.log` recording:
- Request status and timing
- Download progress and statistics
- Error messages and debugging info
- Performance metrics

## 💡 Example Output

```
Starting to scrape latest photos, pages 100-200 (101 pages), 12 photos per page
Getting page 100 of latest photos...
Successfully retrieved 12 latest photos information
Starting concurrent download of 12 latest photos from page 100...
Download completed: abc123_Beautiful sunset over mountains_John Doe.jpg (2048576 bytes)
Download completed: def456_Ocean waves at golden hour_Jane Smith.jpg (1847293 bytes)
...
Page 100 completed, success: 12, failed: 0
Latest photos scraping completed! Total downloaded: 1212 photos, failed: 0
```

## 📄 License

This project is for educational and research purposes only. Please comply with relevant laws and website terms of service.