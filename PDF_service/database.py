import mysql.connector
import json
from config import DB_CONFIG

class DatabaseManager:
    def __init__(self):
        self.config = DB_CONFIG
    
    def get_connection(self, use_database=True):
        if not use_database:
            config = self.config.copy()
            config.pop('database', None)
            conn = mysql.connector.connect(**config)
        else:
            conn = mysql.connector.connect(**self.config)
        
        # ✅ ADD THIS LINE to fix the GROUP BY error
        cursor = conn.cursor()
        cursor.execute("SET SESSION sql_mode=(SELECT REPLACE(@@sql_mode,'ONLY_FULL_GROUP_BY',''))")
        cursor.close()
        
        return conn
    
    def init_database(self):
        conn = self.get_connection(use_database=False)
        cursor = conn.cursor()
        
        cursor.execute("CREATE DATABASE IF NOT EXISTS pdf_recommendation_db")
        cursor.execute("USE pdf_recommendation_db")
        
        # Create Languages table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS languages (
                language_id INT AUTO_INCREMENT PRIMARY KEY,
                language_name VARCHAR(100) NOT NULL UNIQUE,
                language_code VARCHAR(10)
            )
        """)
        
        # Create Publishers table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS publishers (
                publisher_id INT AUTO_INCREMENT PRIMARY KEY,
                publisher_name VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create Authors table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS authors (
                author_id INT AUTO_INCREMENT PRIMARY KEY,
                author_name VARCHAR(255) NOT NULL,
                corporate_body VARCHAR(500),
                meeting VARCHAR(500),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create Keywords table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS keywords (
                keyword_id INT AUTO_INCREMENT PRIMARY KEY,
                keyword VARCHAR(255) NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Main Publications table (formerly pdf_documents)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS publications (
                publication_id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(500) NOT NULL,
                transliterated_title VARCHAR(500),
                parent_title VARCHAR(500),
                language_id INT,
                edition VARCHAR(100),
                year_of_publication INT,
                physical_description TEXT,
                series VARCHAR(500),
                citation TEXT,
                broad_heading VARCHAR(500),
                call_no VARCHAR(100),
                website VARCHAR(500),
                original_source VARCHAR(500),
                file_path VARCHAR(500) NOT NULL,
                publisher_id INT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (language_id) REFERENCES languages(language_id),
                FOREIGN KEY (publisher_id) REFERENCES publishers(publisher_id)
            )
        """)
        
        # Publication-Authors (many-to-many)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS publication_authors (
                publication_id INT,
                author_id INT,
                PRIMARY KEY (publication_id, author_id),
                FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE,
                FOREIGN KEY (author_id) REFERENCES authors(author_id) ON DELETE CASCADE
            )
        """)
        
        # Publication-Keywords (many-to-many)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS publication_keywords (
                publication_id INT,
                keyword_id INT,
                PRIMARY KEY (publication_id, keyword_id),
                FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE,
                FOREIGN KEY (keyword_id) REFERENCES keywords(keyword_id) ON DELETE CASCADE
            )
        """)
        
        # Abstracts table with embeddings
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS abstracts (
                abstract_id INT AUTO_INCREMENT PRIMARY KEY,
                publication_id INT NOT NULL,
                abstract_text TEXT NOT NULL,
                abstract_website VARCHAR(500),
                abstract_embedding LONGTEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
            )
        """)
        
        # Full Text table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS full_texts (
                fulltext_id INT AUTO_INCREMENT PRIMARY KEY,
                publication_id INT NOT NULL,
                fulltext_open_access VARCHAR(500),
                fulltext_copyright VARCHAR(500),
                fulltext_upload VARCHAR(500),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
            )
        """)
        
        # Administrative table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS administrative (
                admin_id INT AUTO_INCREMENT PRIMARY KEY,
                publication_id INT NOT NULL,
                checked_date DATE,
                checked_by VARCHAR(255),
                date_entered DATE,
                entered_by VARCHAR(255),
                public_note TEXT,
                private_note TEXT,
                heading VARCHAR(500),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
            )
        """)
        
        conn.commit()
        cursor.close()
        conn.close()
        print("Database and all tables initialized successfully!")
    
    # ========== LANGUAGE METHODS ==========
    
    def insert_language(self, language_name, language_code=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO languages (language_name, language_code) VALUES (%s, %s)", 
                      (language_name, language_code))
        conn.commit()
        language_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return language_id
    
    def get_language_by_name(self, language_name):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM languages WHERE language_name = %s", (language_name,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result
    
    def get_language_by_id(self, language_id):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM languages WHERE language_id = %s", (language_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result
    
    def get_all_languages(self):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM languages ORDER BY language_name")
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return results
    
    def update_language(self, language_id, language_name=None, language_code=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        update_fields = []
        params = []
        
        if language_name is not None:
            update_fields.append("language_name = %s")
            params.append(language_name)
        if language_code is not None:
            update_fields.append("language_code = %s")
            params.append(language_code)
            
        if not update_fields:
            return False
            
        params.append(language_id)
        query = f"UPDATE languages SET {', '.join(update_fields)} WHERE language_id = %s"
        
        cursor.execute(query, params)
        conn.commit()
        affected_rows = cursor.rowcount
        cursor.close()
        conn.close()
        return affected_rows > 0
    
    def delete_language(self, language_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM languages WHERE language_id = %s", (language_id,))
        conn.commit()
        affected_rows = cursor.rowcount
        cursor.close()
        conn.close()
        return affected_rows > 0
    
    def language_exists(self, language_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM languages WHERE language_id = %s", (language_id,))
        result = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        return result > 0
    
    # ========== PUBLISHER METHODS ==========
    
    def insert_publisher(self, publisher_name):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO publishers (publisher_name) VALUES (%s)", (publisher_name,))
        conn.commit()
        publisher_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return publisher_id
    
    def get_publisher_by_name(self, publisher_name):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM publishers WHERE publisher_name = %s", (publisher_name,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result
    
    def get_publisher_by_id(self, publisher_id):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM publishers WHERE publisher_id = %s", (publisher_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result
    
    def get_all_publishers(self):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM publishers ORDER BY publisher_name")
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return results
    
    def update_publisher(self, publisher_id, publisher_name):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE publishers SET publisher_name = %s WHERE publisher_id = %s", 
                      (publisher_name, publisher_id))
        conn.commit()
        affected_rows = cursor.rowcount
        cursor.close()
        conn.close()
        return affected_rows > 0
    
    def delete_publisher(self, publisher_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM publishers WHERE publisher_id = %s", (publisher_id,))
        conn.commit()
        affected_rows = cursor.rowcount
        cursor.close()
        conn.close()
        return affected_rows > 0
    
    def publisher_exists(self, publisher_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM publishers WHERE publisher_id = %s", (publisher_id,))
        result = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        return result > 0
    
    # ========== AUTHOR METHODS ==========
    
    def insert_author(self, author_name, corporate_body=None, meeting=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO authors (author_name, corporate_body, meeting) VALUES (%s, %s, %s)", 
                      (author_name, corporate_body, meeting))
        conn.commit()
        author_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return author_id
    
    def get_author_by_name(self, author_name):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM authors WHERE author_name = %s", (author_name,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result
    
    def get_author_by_id(self, author_id):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM authors WHERE author_id = %s", (author_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result
    
    def get_all_authors(self):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM authors ORDER BY author_name")
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return results
    
    def update_author(self, author_id, author_name=None, corporate_body=None, meeting=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        update_fields = []
        params = []
        
        if author_name is not None:
            update_fields.append("author_name = %s")
            params.append(author_name)
        if corporate_body is not None:
            update_fields.append("corporate_body = %s")
            params.append(corporate_body)
        if meeting is not None:
            update_fields.append("meeting = %s")
            params.append(meeting)
            
        if not update_fields:
            return False
            
        params.append(author_id)
        query = f"UPDATE authors SET {', '.join(update_fields)} WHERE author_id = %s"
        
        cursor.execute(query, params)
        conn.commit()
        affected_rows = cursor.rowcount
        cursor.close()
        conn.close()
        return affected_rows > 0
    
    def delete_author(self, author_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM authors WHERE author_id = %s", (author_id,))
        conn.commit()
        affected_rows = cursor.rowcount
        cursor.close()
        conn.close()
        return affected_rows > 0
    
    def author_exists(self, author_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM authors WHERE author_id = %s", (author_id,))
        result = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        return result > 0
    
    # ========== KEYWORD METHODS ==========
    
    def insert_keyword(self, keyword):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO keywords (keyword) VALUES (%s)", (keyword,))
        conn.commit()
        keyword_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return keyword_id
    
    def get_keyword_by_name(self, keyword):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM keywords WHERE keyword = %s", (keyword,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result
    
    def get_keyword_by_id(self, keyword_id):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM keywords WHERE keyword_id = %s", (keyword_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result
    
    def get_all_keywords(self):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM keywords ORDER BY keyword")
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return results
    
    def update_keyword(self, keyword_id, keyword):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE keywords SET keyword = %s WHERE keyword_id = %s", 
                      (keyword, keyword_id))
        conn.commit()
        affected_rows = cursor.rowcount
        cursor.close()
        conn.close()
        return affected_rows > 0
    
    def delete_keyword(self, keyword_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM keywords WHERE keyword_id = %s", (keyword_id,))
        conn.commit()
        affected_rows = cursor.rowcount
        cursor.close()
        conn.close()
        return affected_rows > 0
    
    def keyword_exists(self, keyword_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM keywords WHERE keyword_id = %s", (keyword_id,))
        result = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        return result > 0
    
    # ========== MAIN PUBLICATION METHODS ==========
    
    def insert_publication(self, title, file_path, transliterated_title=None, parent_title=None,
                          language_id=None, edition=None, year_of_publication=None, 
                          physical_description=None, series=None, citation=None, 
                          broad_heading=None, call_no=None, website=None, 
                          original_source=None, publisher_id=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO publications 
            (title, transliterated_title, parent_title, language_id, edition, 
             year_of_publication, physical_description, series, citation, 
             broad_heading, call_no, website, original_source, file_path, publisher_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (title, transliterated_title, parent_title, language_id, edition,
              year_of_publication, physical_description, series, citation,
              broad_heading, call_no, website, original_source, file_path, publisher_id))
        
        conn.commit()
        publication_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return publication_id
    
    def update_publication(self, publication_id, title=None, file_path=None, transliterated_title=None, 
                          parent_title=None, language_id=None, edition=None, year_of_publication=None, 
                          physical_description=None, series=None, citation=None, broad_heading=None, 
                          call_no=None, website=None, original_source=None, publisher_id=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        update_fields = []
        params = []
        
        # Add all possible fields to update
        fields = {
            'title': title,
            'file_path': file_path,
            'transliterated_title': transliterated_title,
            'parent_title': parent_title,
            'language_id': language_id,
            'edition': edition,
            'year_of_publication': year_of_publication,
            'physical_description': physical_description,
            'series': series,
            'citation': citation,
            'broad_heading': broad_heading,
            'call_no': call_no,
            'website': website,
            'original_source': original_source,
            'publisher_id': publisher_id
        }
        
        for field, value in fields.items():
            if value is not None:
                update_fields.append(f"{field} = %s")
                params.append(value)
                
        if not update_fields:
            return False
            
        params.append(publication_id)
        query = f"UPDATE publications SET {', '.join(update_fields)} WHERE publication_id = %s"
        
        cursor.execute(query, params)
        conn.commit()
        affected_rows = cursor.rowcount
        cursor.close()
        conn.close()
        return affected_rows > 0
    
    def insert_publication_author(self, publication_id, author_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO publication_authors (publication_id, author_id) VALUES (%s, %s)", 
                      (publication_id, author_id))
        conn.commit()
        cursor.close()
        conn.close()
        return True
    
    def insert_publication_keyword(self, publication_id, keyword_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO publication_keywords (publication_id, keyword_id) VALUES (%s, %s)", 
                      (publication_id, keyword_id))
        conn.commit()
        cursor.close()
        conn.close()
        return True
    
    def delete_publication_authors(self, publication_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM publication_authors WHERE publication_id = %s", (publication_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return True
    
    def delete_publication_keywords(self, publication_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM publication_keywords WHERE publication_id = %s", (publication_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return True
    
    # ========== ABSTRACT METHODS ==========
    
    def insert_abstract(self, publication_id, abstract_text, abstract_website=None, abstract_embedding=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO abstracts (publication_id, abstract_text, abstract_website, abstract_embedding)
            VALUES (%s, %s, %s, %s)
        """, (publication_id, abstract_text, abstract_website, 
              json.dumps(abstract_embedding) if abstract_embedding else None))
        
        conn.commit()
        abstract_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return abstract_id
    
    def update_abstract(self, publication_id, abstract_text=None, abstract_website=None, abstract_embedding=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        update_fields = []
        params = []
        
        if abstract_text is not None:
            update_fields.append("abstract_text = %s")
            params.append(abstract_text)
        if abstract_website is not None:
            update_fields.append("abstract_website = %s")
            params.append(abstract_website)
        if abstract_embedding is not None:
            update_fields.append("abstract_embedding = %s")
            params.append(json.dumps(abstract_embedding))
            
        if not update_fields:
            return False
            
        params.append(publication_id)
        query = f"UPDATE abstracts SET {', '.join(update_fields)} WHERE publication_id = %s"
        
        cursor.execute(query, params)
        conn.commit()
        affected_rows = cursor.rowcount
        cursor.close()
        conn.close()
        return affected_rows > 0
    
    def get_abstracts_with_embeddings(self):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT a.abstract_id, a.publication_id, a.abstract_text, a.abstract_embedding,
                   p.title, p.file_path
            FROM abstracts a
            JOIN publications p ON a.publication_id = p.publication_id
            WHERE a.abstract_embedding IS NOT NULL
        """)
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return results
    
    # ========== FULL TEXT METHODS ==========
    
    def insert_full_text(self, publication_id, fulltext_open_access=None, 
                        fulltext_copyright=None, fulltext_upload=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO full_texts (publication_id, fulltext_open_access, fulltext_copyright, fulltext_upload)
            VALUES (%s, %s, %s, %s)
        """, (publication_id, fulltext_open_access, fulltext_copyright, fulltext_upload))
        
        conn.commit()
        fulltext_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return fulltext_id
    
    # ========== ADMINISTRATIVE METHODS ==========
    
    def insert_administrative(self, publication_id, checked_date=None, checked_by=None,
                             date_entered=None, entered_by=None, public_note=None,
                             private_note=None, heading=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO administrative 
            (publication_id, checked_date, checked_by, date_entered, entered_by, 
             public_note, private_note, heading)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (publication_id, checked_date, checked_by, date_entered, entered_by,
              public_note, private_note, heading))
        
        conn.commit()
        admin_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return admin_id
    
    # ========== GET METHODS ==========
    
    def get_all_publications(self):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT 
                p.publication_id,
                p.title,
                p.transliterated_title,
                p.parent_title,
                p.edition,
                p.year_of_publication,
                p.physical_description,
                p.series,
                p.citation,
                p.broad_heading,
                p.call_no,
                p.website,
                p.original_source,
                p.file_path,
                p.created_at,
                p.updated_at,
                l.language_name,
                pub.publisher_name,
                GROUP_CONCAT(DISTINCT a.author_name) as authors,
                GROUP_CONCAT(DISTINCT k.keyword) as keywords,
                (SELECT ab.abstract_text FROM abstracts ab WHERE ab.publication_id = p.publication_id LIMIT 1) as abstract_text,
                (SELECT ab.abstract_website FROM abstracts ab WHERE ab.publication_id = p.publication_id LIMIT 1) as abstract_website
            FROM publications p
            LEFT JOIN languages l ON p.language_id = l.language_id
            LEFT JOIN publishers pub ON p.publisher_id = pub.publisher_id
            LEFT JOIN publication_authors pa ON p.publication_id = pa.publication_id
            LEFT JOIN authors a ON pa.author_id = a.author_id
            LEFT JOIN publication_keywords pk ON p.publication_id = pk.publication_id
            LEFT JOIN keywords k ON pk.keyword_id = k.keyword_id
            GROUP BY 
                p.publication_id,
                p.title,
                p.transliterated_title,
                p.parent_title,
                p.edition,
                p.year_of_publication,
                p.physical_description,
                p.series,
                p.citation,
                p.broad_heading,
                p.call_no,
                p.website,
                p.original_source,
                p.file_path,
                p.created_at,
                p.updated_at,
                l.language_name,
                pub.publisher_name
            ORDER BY p.created_at DESC
        """)
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return results
    
    def get_publication_by_id(self, publication_id):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT 
                p.publication_id,
                p.title,
                p.transliterated_title,
                p.parent_title,
                p.edition,
                p.year_of_publication,
                p.physical_description,
                p.series,
                p.citation,
                p.broad_heading,
                p.call_no,
                p.website,
                p.original_source,
                p.file_path,
                p.created_at,
                p.updated_at,
                l.language_name,
                pub.publisher_name,
                GROUP_CONCAT(DISTINCT a.author_name) as authors,
                GROUP_CONCAT(DISTINCT k.keyword) as keywords,
                (SELECT ab.abstract_text FROM abstracts ab WHERE ab.publication_id = p.publication_id LIMIT 1) as abstract_text,
                (SELECT ab.abstract_website FROM abstracts ab WHERE ab.publication_id = p.publication_id LIMIT 1) as abstract_website,
                (SELECT ft.fulltext_open_access FROM full_texts ft WHERE ft.publication_id = p.publication_id LIMIT 1) as fulltext_open_access,
                (SELECT ft.fulltext_copyright FROM full_texts ft WHERE ft.publication_id = p.publication_id LIMIT 1) as fulltext_copyright,
                (SELECT ft.fulltext_upload FROM full_texts ft WHERE ft.publication_id = p.publication_id LIMIT 1) as fulltext_upload,
                (SELECT adm.checked_date FROM administrative adm WHERE adm.publication_id = p.publication_id LIMIT 1) as checked_date,
                (SELECT adm.checked_by FROM administrative adm WHERE adm.publication_id = p.publication_id LIMIT 1) as checked_by,
                (SELECT adm.public_note FROM administrative adm WHERE adm.publication_id = p.publication_id LIMIT 1) as public_note,
                (SELECT adm.private_note FROM administrative adm WHERE adm.publication_id = p.publication_id LIMIT 1) as private_note,
                (SELECT adm.heading FROM administrative adm WHERE adm.publication_id = p.publication_id LIMIT 1) as heading
            FROM publications p
            LEFT JOIN languages l ON p.language_id = l.language_id
            LEFT JOIN publishers pub ON p.publisher_id = pub.publisher_id
            LEFT JOIN publication_authors pa ON p.publication_id = pa.publication_id
            LEFT JOIN authors a ON pa.author_id = a.author_id
            LEFT JOIN publication_keywords pk ON p.publication_id = pk.publication_id
            LEFT JOIN keywords k ON pk.keyword_id = k.keyword_id
            WHERE p.publication_id = %s
            GROUP BY 
                p.publication_id,
                p.title,
                p.transliterated_title,
                p.parent_title,
                p.edition,
                p.year_of_publication,
                p.physical_description,
                p.series,
                p.citation,
                p.broad_heading,
                p.call_no,
                p.website,
                p.original_source,
                p.file_path,
                p.created_at,
                p.updated_at,
                l.language_name,
                pub.publisher_name
        """, (publication_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()

        return result
    
    # ========== EXISTENCE CHECK METHODS ==========
    
    def publication_exists(self, publication_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM publications WHERE publication_id = %s", (publication_id,))
        result = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        return result > 0
    
    # ========== DELETE METHODS ==========
    
    def delete_publication(self, publication_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM publications WHERE publication_id = %s", (publication_id,))
        conn.commit()
        affected_rows = cursor.rowcount
        cursor.close()
        conn.close()
        return affected_rows > 0