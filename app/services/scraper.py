import trafilatura
import logging

logger = logging.getLogger(__name__)

def scrape_url(url: str) -> dict:
    """
    Scrapes a URL and extracts the main content text.
    Returns a dictionary with 'text', 'title', and 'metadata'.
    """
    try:
        logger.info(f"Scraping URL: {url}")
        
        # Download the page
        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
            logger.error(f"Failed to fetch URL: {url}")
            return {"error": "Failed to download content from the provided URL."}
            
        # Extract main content
        # include_comments=False, include_tables=True, no_fallback=False
        result = trafilatura.extract(
            downloaded, 
            include_comments=False, 
            include_tables=True,
            output_format='markdown' # Markdown is better for LLM context
        )
        
        if not result:
            logger.error(f"No content extracted from: {url}")
            return {"error": "Could not extract meaningful content from the page."}

        # Get metadata
        metadata = trafilatura.extract_metadata(downloaded)
        title = metadata.title if metadata and metadata.title else "Untitled Web Page"
        
        return {
            "text": result,
            "title": title,
            "url": url,
            "metadata": {
                "author": metadata.author if metadata else None,
                "date": metadata.date if metadata else None,
                "sitename": metadata.sitename if metadata else None
            }
        }
        
    except Exception as e:
        logger.exception(f"Unexpected error scraping {url}: {e}")
        return {"error": f"Scraping failed: {str(e)}"}
