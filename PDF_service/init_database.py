from database import DatabaseManager
from sentence_transformers import SentenceTransformer
from config import EMBEDDING_MODEL

def create_dummy_data():
    db = DatabaseManager()
    model = SentenceTransformer(EMBEDDING_MODEL)
    
    # Create sample languages
    languages = [
        {"name": "English", "code": "en"},
        {"name": "French", "code": "fr"},
        {"name": "German", "code": "de"}
    ]
    
    for lang in languages:
        db.insert_language(lang["name"], lang["code"])
        print(f"Created language: {lang['name']}")
    
    # Create sample publishers
    publishers = [
        "Springer Nature",
        "Elsevier",
        "IEEE Publications",
        "ACM Digital Library"
    ]
    
    for publisher in publishers:
        db.insert_publisher(publisher)
        print(f"Created publisher: {publisher}")
    
    # Create sample authors
    authors = [
        {"name": "Dr. John Smith", "corporate_body": "MIT", "meeting": None},
        {"name": "Jane Doe", "corporate_body": "Stanford University", "meeting": None},
        {"name": "Prof. Michael Chen", "corporate_body": "Google Research", "meeting": "NeurIPS 2023"},
        {"name": "Dr. Sarah Johnson", "corporate_body": "Microsoft Research", "meeting": "ICML 2024"}
    ]
    
    for author in authors:
        db.insert_author(author["name"], author["corporate_body"], author["meeting"])
        print(f"Created author: {author['name']}")
    
    # Create sample keywords
    keywords = [
        "machine learning", "artificial intelligence", "deep learning", 
        "natural language processing", "computer vision", "python programming",
        "data science", "neural networks", "reinforcement learning"
    ]
    
    for keyword in keywords:
        db.insert_keyword(keyword)
        print(f"Created keyword: {keyword}")
    
    # Create sample publications with complete data
    publications = [
        {
            "title": "Introduction to Machine Learning",
            "transliterated_title": "Introduction to Machine Learning",
            "parent_title": "Computer Science Series",
            "language_name": "English",
            "edition": "2nd Edition",
            "year_of_publication": 2023,
            "physical_description": "350 pages, illustrations",
            "series": "Advanced Computing",
            "citation": "Smith, J. (2023). Introduction to Machine Learning. Springer.",
            "broad_heading": "Computer Science",
            "call_no": "QA76.59.S65",
            "website": "https://example.com/ml-intro",
            "original_source": "Springer Publications",
            "file_path": "/pdfs/ml_introduction_2023.pdf",
            "publisher_name": "Springer Nature",
            "author_names": ["Dr. John Smith", "Prof. Michael Chen"],
            "keywords": ["machine learning", "artificial intelligence", "deep learning"],
            "abstract_text": "This comprehensive book covers fundamental machine learning concepts including supervised learning, unsupervised learning, and neural networks. It provides practical examples and implementations in Python for beginners and intermediate learners.",
            "abstract_website": "https://example.com/ml-abstract"
        },
        {
            "title": "Advanced Python Programming",
            "transliterated_title": "Advanced Python Programming",
            "parent_title": "Programming Mastery Series",
            "language_name": "English",
            "edition": "1st Edition",
            "year_of_publication": 2024,
            "physical_description": "280 pages, code examples",
            "series": "Software Development",
            "citation": "Doe, J. (2024). Advanced Python Programming. Elsevier.",
            "broad_heading": "Software Engineering",
            "call_no": "QA76.73.P98 D63",
            "website": "https://example.com/python-advanced",
            "original_source": "Elsevier Publications",
            "file_path": "/pdfs/advanced_python_2024.pdf",
            "publisher_name": "Elsevier",
            "author_names": ["Jane Doe", "Dr. Sarah Johnson"],
            "keywords": ["python programming", "data science", "software development"],
            "abstract_text": "Advanced guide to Python programming covering advanced topics such as decorators, generators, context managers, and metaprogramming. Includes real-world projects and best practices for professional Python development.",
            "abstract_website": "https://example.com/python-abstract"
        },
        {
            "title": "Deep Learning for Computer Vision",
            "transliterated_title": "Deep Learning pour la Vision par Ordinateur",
            "parent_title": "AI Research Series",
            "language_name": "French",
            "edition": "3rd Edition",
            "year_of_publication": 2023,
            "physical_description": "420 pages, color images",
            "series": "Artificial Intelligence",
            "citation": "Chen, M. (2023). Deep Learning for Computer Vision. IEEE.",
            "broad_heading": "Computer Vision",
            "call_no": "TA1634.C44",
            "website": "https://example.com/cv-deep-learning",
            "original_source": "IEEE Publications",
            "file_path": "/pdfs/deep_learning_cv_2023.pdf",
            "publisher_name": "IEEE Publications",
            "author_names": ["Prof. Michael Chen"],
            "keywords": ["deep learning", "computer vision", "neural networks", "image processing"],
            "abstract_text": "Comprehensive exploration of deep learning techniques applied to computer vision tasks. Covers convolutional neural networks, object detection, image segmentation, and generative models with practical implementations.",
            "abstract_website": "https://example.com/cv-abstract"
        },
        {
            "title": "Natural Language Processing with Transformers",
            "transliterated_title": "自然言語処理とトランスフォーマー",
            "parent_title": "NLP Research Series",
            "language_name": "English",
            "edition": "1st Edition",
            "year_of_publication": 2024,
            "physical_description": "320 pages, diagrams",
            "series": "Computational Linguistics",
            "citation": "Johnson, S. (2024). NLP with Transformers. ACM.",
            "broad_heading": "Computational Linguistics",
            "call_no": "P98.J64",
            "website": "https://example.com/nlp-transformers",
            "original_source": "ACM Digital Library",
            "file_path": "/pdfs/nlp_transformers_2024.pdf",
            "publisher_name": "ACM Digital Library",
            "author_names": ["Dr. Sarah Johnson", "Dr. John Smith"],
            "keywords": ["natural language processing", "transformers", "deep learning", "text analysis"],
            "abstract_text": "Modern approaches to natural language processing using transformer architectures. Detailed coverage of BERT, GPT, and other transformer models with applications in text classification, generation, and understanding.",
            "abstract_website": "https://example.com/nlp-abstract"
        }
    ]
    
    for pub in publications:
        # Handle language
        language = db.get_language_by_name(pub["language_name"])
        language_id = language["language_id"] if language else None
        
        # Handle publisher
        publisher = db.get_publisher_by_name(pub["publisher_name"])
        publisher_id = publisher["publisher_id"] if publisher else None
        
        # Insert main publication
        publication_id = db.insert_publication(
            title=pub["title"],
            file_path=pub["file_path"],
            transliterated_title=pub["transliterated_title"],
            parent_title=pub["parent_title"],
            language_id=language_id,
            edition=pub["edition"],
            year_of_publication=pub["year_of_publication"],
            physical_description=pub["physical_description"],
            series=pub["series"],
            citation=pub["citation"],
            broad_heading=pub["broad_heading"],
            call_no=pub["call_no"],
            website=pub["website"],
            original_source=pub["original_source"],
            publisher_id=publisher_id
        )
        
        print(f"Created publication: {pub['title']} (ID: {publication_id})")
        
        # Handle authors
        if pub.get("author_names"):
            for author_name in pub["author_names"]:
                author = db.get_author_by_name(author_name)
                if author:
                    db.insert_publication_author(publication_id, author["author_id"])
                    print(f"  - Linked author: {author_name}")
        
        # Handle keywords
        if pub.get("keywords"):
            for keyword in pub["keywords"]:
                keyword_obj = db.get_keyword_by_name(keyword)
                if keyword_obj:
                    db.insert_publication_keyword(publication_id, keyword_obj["keyword_id"])
                    print(f"  - Linked keyword: {keyword}")
        
        # Handle abstract with embedding
        if pub.get("abstract_text"):
            abstract_embedding = model.encode(pub["abstract_text"]).tolist()
            db.insert_abstract(
                publication_id=publication_id,
                abstract_text=pub["abstract_text"],
                abstract_website=pub.get("abstract_website"),
                abstract_embedding=abstract_embedding
            )
            print(f"  - Created abstract with embedding")
        
        # Add full text info
        db.insert_full_text(
            publication_id=publication_id,
            fulltext_open_access=f"https://example.com/open/{publication_id}",
            fulltext_copyright=f"https://example.com/copyright/{publication_id}",
            fulltext_upload=pub["file_path"]
        )
        print(f"  - Added full text information")
        
        # Add administrative info
        db.insert_administrative(
            publication_id=publication_id,
            checked_by="System Admin",
            entered_by="Data Loader",
            public_note="Automatically generated sample data",
            heading=pub["broad_heading"]
        )
        print(f"  - Added administrative data")
        
        print(f"  ✓ Publication {pub['title']} completed\n")
    
    print("Dummy data creation completed successfully!")
    print("\nSample data includes:")
    print("- 4 publications with complete metadata")
    print("- 4 authors with affiliations")
    print("- 9 keywords across different domains")
    print("- Abstracts with AI-generated embeddings")
    print("- Full text and administrative information")

if __name__ == "__main__":
    db = DatabaseManager()
    print("Initializing database...")
    db.init_database()
    print("Creating dummy data...")
    create_dummy_data()
    print("\n✅ Database initialization completed!")
    print("🚀 You can now start the FastAPI server and test the endpoints.")