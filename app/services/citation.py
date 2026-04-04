from app.vector_store.chroma_client import get_chroma_collection

def generate_bibliography(user_id: int, folder_id: int = None, format: str = "bibtex") -> str:
    """
    Extracts all unique sources from a folder/user and generates a formatted bibliography.
    Supported formats: 'bibtex', 'apa'
    """
    collection = get_chroma_collection()
    
    # Build filter
    where_filter = {"user_id": user_id}
    if folder_id:
        where_filter["folder_id"] = folder_id
        
    results = collection.get(where=where_filter, include=["metadatas"])
    
    if not results or not results.get("metadatas"):
        return "No knowledge shards found for bibliography generation."
        
    # De-duplicate sources by filename/url
    unique_sources = {}
    for meta in results["metadatas"]:
        source_name = meta.get("file_name") or meta.get("url")
        if source_name and source_name not in unique_sources:
            unique_sources[source_name] = meta
            
    if not unique_sources:
        return "No citeable sources found."

    output = []
    if format == "bibtex":
        output.append("% --- Antigravity Bibliography Export ---")
        for i, (name, meta) in enumerate(unique_sources.items()):
            cite_key = re_sub_key(name) + f"_{i}"
            title = name
            source_type = meta.get("source_type", "misc")
            
            if source_type == "youtube":
                entry = f"@misc{{{cite_key},\n  title = {{{title}}},\n  howpublished = {{YouTube Transcript}},\n  year = {{2024}}\n}}"
            elif source_type == "web":
                entry = f"@webpage{{{cite_key},\n  title = {{{title}}},\n  url = {{{meta.get('url', '')}}},\n  note = {{Scraped via Antigravity Engine}}\n}}"
            else:
                entry = f"@article{{{cite_key},\n  title = {{{title}}},\n  author = {{Personal Knowledge Repository}},\n  year = {{2024}}\n}}"
            output.append(entry)
            
    elif format == "apa":
        output.append("### BIBLIOGRAPHY (APA Style)\n")
        for name, meta in unique_sources.items():
            source_type = meta.get("source_type", "document")
            if source_type == "youtube":
                entry = f"* {name}. (2024). [Video Transcript]. YouTube."
            elif source_type == "web":
                entry = f"* {name}. (2024). Retrieved from {meta.get('url', 'Unknown URL')}"
            else:
                entry = f"* Personal Repository. (2024). {name}. [Internal Document]."
            output.append(entry)

    return "\n\n".join(output)

def re_sub_key(s):
    """Sanitize filename for BibTeX key."""
    import re
    cleaned = re.sub(r'[^a-zA-Z0-9]', '_', s)
    return cleaned[:15].lower()
