from fastapi import FastAPI, HTTPException, status, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime, date
import numpy as np
import json
from sentence_transformers import SentenceTransformer

# Database import
from database import DatabaseManager
from config import EMBEDDING_MODEL, CORS_ORIGINS

app = FastAPI(title="Publication Recommendation API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========== REQUEST MODELS ==========

class LanguageCreateRequest(BaseModel):
    language_name: str
    language_code: Optional[str] = None

class LanguageUpdateRequest(BaseModel):
    language_name: Optional[str] = None
    language_code: Optional[str] = None

class PublisherCreateRequest(BaseModel):
    publisher_name: str

class PublisherUpdateRequest(BaseModel):
    publisher_name: Optional[str] = None

class AuthorCreateRequest(BaseModel):
    author_name: str
    corporate_body: Optional[str] = None
    meeting: Optional[str] = None

class AuthorUpdateRequest(BaseModel):
    author_name: Optional[str] = None
    corporate_body: Optional[str] = None
    meeting: Optional[str] = None

class KeywordCreateRequest(BaseModel):
    keyword: str

class KeywordUpdateRequest(BaseModel):
    keyword: Optional[str] = None

class PublicationCreateRequest(BaseModel):
    # Main publication fields
    title: str
    file_path: str
    transliterated_title: Optional[str] = None
    parent_title: Optional[str] = None
    language_name: Optional[str] = None
    edition: Optional[str] = None
    year_of_publication: Optional[int] = None
    physical_description: Optional[str] = None
    series: Optional[str] = None
    citation: Optional[str] = None
    broad_heading: Optional[str] = None
    call_no: Optional[str] = None
    website: Optional[str] = None
    original_source: Optional[str] = None
    publisher_name: Optional[str] = None
    
    # Related entities
    author_names: Optional[List[str]] = None
    keywords: Optional[List[str]] = None
    abstract_text: Optional[str] = None
    abstract_website: Optional[str] = None

class PublicationUpdateRequest(BaseModel):
    title: Optional[str] = None
    file_path: Optional[str] = None
    transliterated_title: Optional[str] = None
    parent_title: Optional[str] = None
    language_name: Optional[str] = None
    edition: Optional[str] = None
    year_of_publication: Optional[int] = None
    physical_description: Optional[str] = None
    series: Optional[str] = None
    citation: Optional[str] = None
    broad_heading: Optional[str] = None
    call_no: Optional[str] = None
    website: Optional[str] = None
    original_source: Optional[str] = None
    publisher_name: Optional[str] = None
    author_names: Optional[List[str]] = None
    keywords: Optional[List[str]] = None
    abstract_text: Optional[str] = None
    abstract_website: Optional[str] = None

class AbstractCreateRequest(BaseModel):
    publication_id: int
    abstract_text: str
    abstract_website: Optional[str] = None

class FullTextCreateRequest(BaseModel):
    publication_id: int
    fulltext_open_access: Optional[str] = None
    fulltext_copyright: Optional[str] = None
    fulltext_upload: Optional[str] = None

class AdministrativeCreateRequest(BaseModel):
    publication_id: int
    checked_date: Optional[date] = None
    checked_by: Optional[str] = None
    date_entered: Optional[date] = None
    entered_by: Optional[str] = None
    public_note: Optional[str] = None
    private_note: Optional[str] = None
    heading: Optional[str] = None

class SearchRequest(BaseModel):
    description: str
    top_k: int = 3

# ========== RESPONSE MODELS ==========

class LanguageResponse(BaseModel):
    language_id: int
    language_name: str
    language_code: Optional[str]
    created_at: datetime

class PublisherResponse(BaseModel):
    publisher_id: int
    publisher_name: str
    created_at: datetime

class AuthorResponse(BaseModel):
    author_id: int
    author_name: str
    corporate_body: Optional[str]
    meeting: Optional[str]
    created_at: datetime

class KeywordResponse(BaseModel):
    keyword_id: int
    keyword: str
    created_at: datetime

class PublicationResponse(BaseModel):
    publication_id: int
    title: str
    transliterated_title: Optional[str]
    parent_title: Optional[str]
    language_name: Optional[str]
    edition: Optional[str]
    year_of_publication: Optional[int]
    physical_description: Optional[str]
    series: Optional[str]
    citation: Optional[str]
    broad_heading: Optional[str]
    call_no: Optional[str]
    website: Optional[str]
    original_source: Optional[str]
    file_path: str
    publisher_name: Optional[str]
    authors: List[str]
    keywords: List[str]
    abstract_text: Optional[str]
    abstract_website: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class SearchResult(BaseModel):
    publication_id: int
    title: str
    authors: List[str]
    abstract_text: Optional[str]
    file_path: str
    similarity_score: float

class PublicationRecommender:
    def __init__(self):
        self.model = SentenceTransformer(EMBEDDING_MODEL)
        self.db = DatabaseManager()
    
    def cosine_similarity(self, vec1, vec2):
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return np.dot(vec1, vec2) / (norm1 * norm2)
    
    def generate_embedding(self, text):
        return self.model.encode(text).tolist()
    
    def search_similar_publications(self, user_description: str, top_k: int = 3):
        query_embedding = self.model.encode(user_description)
        abstracts = self.db.get_abstracts_with_embeddings()
        
        results = []
        for abstract in abstracts:
            if abstract['abstract_embedding']:
                stored_embedding = np.array(json.loads(abstract['abstract_embedding']))
                similarity = self.cosine_similarity(query_embedding, stored_embedding)
                
                # Get authors for this publication
                publication = self.db.get_publication_by_id(abstract['publication_id'])
                authors = publication.get('authors', '').split(',') if publication and publication.get('authors') else []
                
                results.append({
                    'publication_id': abstract['publication_id'],
                    'title': abstract['title'],
                    'authors': authors,
                    'abstract_text': abstract['abstract_text'],
                    'file_path': abstract['file_path'],
                    'similarity_score': float(similarity)
                })
        
        results.sort(key=lambda x: x['similarity_score'], reverse=True)
        return results[:top_k]

    def format_publication_response(self, publication_data: dict) -> dict:
        """Format database response to match PublicationResponse model"""
        return {
            'publication_id': publication_data['publication_id'],
            'title': publication_data['title'],
            'transliterated_title': publication_data.get('transliterated_title'),
            'parent_title': publication_data.get('parent_title'),
            'language_name': publication_data.get('language_name'),
            'edition': publication_data.get('edition'),
            'year_of_publication': publication_data.get('year_of_publication'),
            'physical_description': publication_data.get('physical_description'),
            'series': publication_data.get('series'),
            'citation': publication_data.get('citation'),
            'broad_heading': publication_data.get('broad_heading'),
            'call_no': publication_data.get('call_no'),
            'website': publication_data.get('website'),
            'original_source': publication_data.get('original_source'),
            'file_path': publication_data['file_path'],
            'publisher_name': publication_data.get('publisher_name'),
            'authors': publication_data.get('authors', '').split(',') if publication_data.get('authors') else [],
            'keywords': publication_data.get('keywords', '').split(',') if publication_data.get('keywords') else [],
            'abstract_text': publication_data.get('abstract_text'),
            'abstract_website': publication_data.get('abstract_website'),
            'created_at': publication_data.get('created_at', datetime.now()),
            'updated_at': publication_data.get('updated_at', datetime.now())
        }

recommender = PublicationRecommender()

# ========== HEALTH CHECK ==========

@app.get("/")
async def root():
    return {"message": "Publication Recommendation System API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now()}

# ========== LANGUAGE ENDPOINTS ==========

@app.post("/languages", response_model=LanguageResponse, status_code=status.HTTP_201_CREATED)
async def create_language(request: LanguageCreateRequest):
    try:
        language_id = recommender.db.insert_language(
            request.language_name, 
            request.language_code
        )
        language = recommender.db.get_language_by_id(language_id)
        return language
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating language: {str(e)}")

@app.get("/languages", response_model=List[LanguageResponse])
async def get_all_languages():
    try:
        languages = recommender.db.get_all_languages()
        return languages
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching languages: {str(e)}")

@app.get("/languages/{language_id}", response_model=LanguageResponse)
async def get_language(language_id: int):
    language = recommender.db.get_language_by_id(language_id)
    if not language:
        raise HTTPException(status_code=404, detail="Language not found")
    return language

@app.put("/languages/{language_id}", response_model=LanguageResponse)
async def update_language(language_id: int, request: LanguageUpdateRequest):
    if not recommender.db.language_exists(language_id):
        raise HTTPException(status_code=404, detail="Language not found")
    
    try:
        success = recommender.db.update_language(
            language_id, 
            request.language_name, 
            request.language_code
        )
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update language")
        
        updated_language = recommender.db.get_language_by_id(language_id)
        return updated_language
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating language: {str(e)}")

@app.delete("/languages/{language_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_language(language_id: int):
    if not recommender.db.language_exists(language_id):
        raise HTTPException(status_code=404, detail="Language not found")
    
    try:
        success = recommender.db.delete_language(language_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete language")
        return {"message": "Language deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting language: {str(e)}")

# ========== PUBLISHER ENDPOINTS ==========

@app.post("/publishers", response_model=PublisherResponse, status_code=status.HTTP_201_CREATED)
async def create_publisher(request: PublisherCreateRequest):
    try:
        publisher_id = recommender.db.insert_publisher(request.publisher_name)
        publisher = recommender.db.get_publisher_by_id(publisher_id)
        return publisher
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating publisher: {str(e)}")

@app.get("/publishers", response_model=List[PublisherResponse])
async def get_all_publishers():
    try:
        publishers = recommender.db.get_all_publishers()
        return publishers
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching publishers: {str(e)}")

@app.get("/publishers/{publisher_id}", response_model=PublisherResponse)
async def get_publisher(publisher_id: int):
    publisher = recommender.db.get_publisher_by_id(publisher_id)
    if not publisher:
        raise HTTPException(status_code=404, detail="Publisher not found")
    return publisher

@app.put("/publishers/{publisher_id}", response_model=PublisherResponse)
async def update_publisher(publisher_id: int, request: PublisherUpdateRequest):
    if not recommender.db.publisher_exists(publisher_id):
        raise HTTPException(status_code=404, detail="Publisher not found")
    
    try:
        success = recommender.db.update_publisher(publisher_id, request.publisher_name)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update publisher")
        
        updated_publisher = recommender.db.get_publisher_by_id(publisher_id)
        return updated_publisher
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating publisher: {str(e)}")

@app.delete("/publishers/{publisher_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_publisher(publisher_id: int):
    if not recommender.db.publisher_exists(publisher_id):
        raise HTTPException(status_code=404, detail="Publisher not found")
    
    try:
        success = recommender.db.delete_publisher(publisher_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete publisher")
        return {"message": "Publisher deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting publisher: {str(e)}")

# ========== AUTHOR ENDPOINTS ==========

@app.post("/authors", response_model=AuthorResponse, status_code=status.HTTP_201_CREATED)
async def create_author(request: AuthorCreateRequest):
    try:
        author_id = recommender.db.insert_author(
            request.author_name,
            request.corporate_body,
            request.meeting
        )
        author = recommender.db.get_author_by_id(author_id)
        return author
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating author: {str(e)}")

@app.get("/authors", response_model=List[AuthorResponse])
async def get_all_authors():
    try:
        authors = recommender.db.get_all_authors()
        return authors
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching authors: {str(e)}")

@app.get("/authors/{author_id}", response_model=AuthorResponse)
async def get_author(author_id: int):
    author = recommender.db.get_author_by_id(author_id)
    if not author:
        raise HTTPException(status_code=404, detail="Author not found")
    return author

@app.put("/authors/{author_id}", response_model=AuthorResponse)
async def update_author(author_id: int, request: AuthorUpdateRequest):
    if not recommender.db.author_exists(author_id):
        raise HTTPException(status_code=404, detail="Author not found")
    
    try:
        success = recommender.db.update_author(
            author_id,
            request.author_name,
            request.corporate_body,
            request.meeting
        )
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update author")
        
        updated_author = recommender.db.get_author_by_id(author_id)
        return updated_author
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating author: {str(e)}")

@app.delete("/authors/{author_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_author(author_id: int):
    if not recommender.db.author_exists(author_id):
        raise HTTPException(status_code=404, detail="Author not found")
    
    try:
        success = recommender.db.delete_author(author_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete author")
        return {"message": "Author deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting author: {str(e)}")

# ========== KEYWORD ENDPOINTS ==========

@app.post("/keywords", response_model=KeywordResponse, status_code=status.HTTP_201_CREATED)
async def create_keyword(request: KeywordCreateRequest):
    try:
        keyword_id = recommender.db.insert_keyword(request.keyword)
        keyword = recommender.db.get_keyword_by_id(keyword_id)
        return keyword
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating keyword: {str(e)}")

@app.get("/keywords", response_model=List[KeywordResponse])
async def get_all_keywords():
    try:
        keywords = recommender.db.get_all_keywords()
        return keywords
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching keywords: {str(e)}")

@app.get("/keywords/{keyword_id}", response_model=KeywordResponse)
async def get_keyword(keyword_id: int):
    keyword = recommender.db.get_keyword_by_id(keyword_id)
    if not keyword:
        raise HTTPException(status_code=404, detail="Keyword not found")
    return keyword

@app.put("/keywords/{keyword_id}", response_model=KeywordResponse)
async def update_keyword(keyword_id: int, request: KeywordUpdateRequest):
    if not recommender.db.keyword_exists(keyword_id):
        raise HTTPException(status_code=404, detail="Keyword not found")
    
    try:
        success = recommender.db.update_keyword(keyword_id, request.keyword)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update keyword")
        
        updated_keyword = recommender.db.get_keyword_by_id(keyword_id)
        return updated_keyword
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating keyword: {str(e)}")

@app.delete("/keywords/{keyword_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_keyword(keyword_id: int):
    if not recommender.db.keyword_exists(keyword_id):
        raise HTTPException(status_code=404, detail="Keyword not found")
    
    try:
        success = recommender.db.delete_keyword(keyword_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete keyword")
        return {"message": "Keyword deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting keyword: {str(e)}")

# ========== PUBLICATION ENDPOINTS ==========

@app.post("/publications", response_model=PublicationResponse, status_code=status.HTTP_201_CREATED)
async def create_publication(request: PublicationCreateRequest):
    try:
        # Handle language
        language_id = None
        if request.language_name:
            language = recommender.db.get_language_by_name(request.language_name)
            if not language:
                language_id = recommender.db.insert_language(request.language_name)
            else:
                language_id = language['language_id']
        
        # Handle publisher
        publisher_id = None
        if request.publisher_name:
            publisher = recommender.db.get_publisher_by_name(request.publisher_name)
            if not publisher:
                publisher_id = recommender.db.insert_publisher(request.publisher_name)
            else:
                publisher_id = publisher['publisher_id']
        
        # Insert main publication
        publication_id = recommender.db.insert_publication(
            title=request.title,
            file_path=request.file_path,
            transliterated_title=request.transliterated_title,
            parent_title=request.parent_title,
            language_id=language_id,
            edition=request.edition,
            year_of_publication=request.year_of_publication,
            physical_description=request.physical_description,
            series=request.series,
            citation=request.citation,
            broad_heading=request.broad_heading,
            call_no=request.call_no,
            website=request.website,
            original_source=request.original_source,
            publisher_id=publisher_id
        )
        
        # Handle authors
        if request.author_names:
            for author_name in request.author_names:
                author = recommender.db.get_author_by_name(author_name)
                if not author:
                    author_id = recommender.db.insert_author(author_name)
                else:
                    author_id = author['author_id']
                recommender.db.insert_publication_author(publication_id, author_id)
        
        # Handle keywords
        if request.keywords:
            for keyword in request.keywords:
                keyword_obj = recommender.db.get_keyword_by_name(keyword)
                if not keyword_obj:
                    keyword_id = recommender.db.insert_keyword(keyword)
                else:
                    keyword_id = keyword_obj['keyword_id']
                recommender.db.insert_publication_keyword(publication_id, keyword_id)
        
        # Handle abstract with embedding
        if request.abstract_text:
            abstract_embedding = recommender.generate_embedding(request.abstract_text)
            recommender.db.insert_abstract(
                publication_id=publication_id,
                abstract_text=request.abstract_text,
                abstract_website=request.abstract_website,
                abstract_embedding=abstract_embedding
            )
        
        # Get the created publication with all related data
        publication = recommender.db.get_publication_by_id(publication_id)
        if not publication:
            raise HTTPException(status_code=404, detail="Publication not found after creation")
        
        return recommender.format_publication_response(publication)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating publication: {str(e)}")

@app.get("/publications", response_model=List[PublicationResponse])
async def get_all_publications(
    year: Optional[int] = Query(None, description="Filter by publication year"),
    author: Optional[str] = Query(None, description="Filter by author name"),
    keyword: Optional[str] = Query(None, description="Filter by keyword"),
    publisher: Optional[str] = Query(None, description="Filter by publisher"),
    language: Optional[str] = Query(None, description="Filter by language"),
    limit: int = Query(100, description="Number of results to return"),
    offset: int = Query(0, description="Offset for pagination")
):
    try:
        publications = recommender.db.get_all_publications()
        
        # Apply filters
        filtered_publications = []
        for pub in publications:
            # Year filter
            if year and pub.get('year_of_publication') != year:
                continue
            
            # Author filter
            if author and author.lower() not in pub.get('authors', '').lower():
                continue
            
            # Keyword filter
            if keyword and keyword.lower() not in pub.get('keywords', '').lower():
                continue
            
            # Publisher filter
            if publisher and publisher.lower() not in pub.get('publisher_name', '').lower():
                continue
            
            # Language filter
            if language and language.lower() not in pub.get('language_name', '').lower():
                continue
            
            filtered_publications.append(pub)
        
        # Apply pagination
        paginated_publications = filtered_publications[offset:offset + limit]
        
        return [recommender.format_publication_response(pub) for pub in paginated_publications]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching publications: {str(e)}")

@app.get("/publications/{publication_id}", response_model=PublicationResponse)
async def get_publication(publication_id: int):
    publication = recommender.db.get_publication_by_id(publication_id)
    if not publication:
        raise HTTPException(status_code=404, detail="Publication not found")
    return recommender.format_publication_response(publication)

@app.put("/publications/{publication_id}", response_model=PublicationResponse)
async def update_publication(publication_id: int, request: PublicationUpdateRequest):
    if not recommender.db.publication_exists(publication_id):
        raise HTTPException(status_code=404, detail="Publication not found")
    
    try:
        # Handle language update
        language_id = None
        if request.language_name:
            language = recommender.db.get_language_by_name(request.language_name)
            if not language:
                language_id = recommender.db.insert_language(request.language_name)
            else:
                language_id = language['language_id']
        
        # Handle publisher update
        publisher_id = None
        if request.publisher_name:
            publisher = recommender.db.get_publisher_by_name(request.publisher_name)
            if not publisher:
                publisher_id = recommender.db.insert_publisher(request.publisher_name)
            else:
                publisher_id = publisher['publisher_id']
        
        # Update main publication
        success = recommender.db.update_publication(
            publication_id=publication_id,
            title=request.title,
            file_path=request.file_path,
            transliterated_title=request.transliterated_title,
            parent_title=request.parent_title,
            language_id=language_id,
            edition=request.edition,
            year_of_publication=request.year_of_publication,
            physical_description=request.physical_description,
            series=request.series,
            citation=request.citation,
            broad_heading=request.broad_heading,
            call_no=request.call_no,
            website=request.website,
            original_source=request.original_source,
            publisher_id=publisher_id
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update publication")
        
        # Handle authors update if provided
        if request.author_names is not None:
            # Remove existing authors
            recommender.db.delete_publication_authors(publication_id)
            # Add new authors
            for author_name in request.author_names:
                author = recommender.db.get_author_by_name(author_name)
                if not author:
                    author_id = recommender.db.insert_author(author_name)
                else:
                    author_id = author['author_id']
                recommender.db.insert_publication_author(publication_id, author_id)
        
        # Handle keywords update if provided
        if request.keywords is not None:
            # Remove existing keywords
            recommender.db.delete_publication_keywords(publication_id)
            # Add new keywords
            for keyword in request.keywords:
                keyword_obj = recommender.db.get_keyword_by_name(keyword)
                if not keyword_obj:
                    keyword_id = recommender.db.insert_keyword(keyword)
                else:
                    keyword_id = keyword_obj['keyword_id']
                recommender.db.insert_publication_keyword(publication_id, keyword_id)
        
        # Handle abstract update if provided
        if request.abstract_text:
            abstract_embedding = recommender.generate_embedding(request.abstract_text)
            recommender.db.update_abstract(
                publication_id=publication_id,
                abstract_text=request.abstract_text,
                abstract_website=request.abstract_website,
                abstract_embedding=abstract_embedding
            )
        
        # Get the updated publication
        updated_publication = recommender.db.get_publication_by_id(publication_id)
        return recommender.format_publication_response(updated_publication)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating publication: {str(e)}")

@app.delete("/publications/{publication_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_publication(publication_id: int):
    if not recommender.db.publication_exists(publication_id):
        raise HTTPException(status_code=404, detail="Publication not found")
    
    try:
        success = recommender.db.delete_publication(publication_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete publication")
        return {"message": "Publication deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting publication: {str(e)}")

# ========== SEARCH ENDPOINT ==========

@app.post("/search")
async def search_publications(request: SearchRequest):
    try:
        results = recommender.search_similar_publications(request.description, request.top_k)
        return {"results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ========== ABSTRACT ENDPOINTS ==========

@app.post("/abstracts", status_code=status.HTTP_201_CREATED)
async def create_abstract(request: AbstractCreateRequest):
    try:
        if not recommender.db.publication_exists(request.publication_id):
            raise HTTPException(status_code=404, detail="Publication not found")
        
        abstract_embedding = recommender.generate_embedding(request.abstract_text)
        abstract_id = recommender.db.insert_abstract(
            request.publication_id,
            request.abstract_text,
            request.abstract_website,
            abstract_embedding
        )
        return {"abstract_id": abstract_id, "message": "Abstract created with embedding"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating abstract: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)