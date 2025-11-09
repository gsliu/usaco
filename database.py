"""
Database operations module - Normalized three-table structure
Handles student, gold_to_platinum, and finalists tables
"""

import mysql.connector
from mysql.connector import Error
from typing import List, Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class DatabaseManager:
    """MySQL Database Manager - Three-table normalized structure"""
    
    def __init__(self, host='localhost', database='usaco_promotions', 
                 user='root', password=''):
        """
        Initialize database connection
        """
        self.host = host
        self.database = database
        self.user = user
        self.password = password
        self.connection = None
    
    def connect(self):
        """Establish database connection"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password,
                charset='utf8mb4',
                collation='utf8mb4_unicode_ci'
            )
            
            if self.connection.is_connected():
                logger.info(f"Successfully connected to MySQL database: {self.database}")
                return True
                
        except Error as e:
            logger.error(f"Failed to connect to database: {e}")
            return False
    
    def disconnect(self):
        """Close database connection"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            logger.info("Database connection closed")
    
    def clear_all_data(self) -> bool:
        """
        Clear all data from the database tables
        
        Returns:
            True if successful
        """
        if not self.connection or not self.connection.is_connected():
            logger.error("Database not connected")
            return False
        
        try:
            cursor = self.connection.cursor()
            
            # Delete in order to respect foreign key constraints
            logger.info("Clearing finalists table...")
            cursor.execute("DELETE FROM finalists")
            finalists_count = cursor.rowcount
            
            logger.info("Clearing gold_to_platinum table...")
            cursor.execute("DELETE FROM gold_to_platinum")
            gold_count = cursor.rowcount
            
            logger.info("Clearing usa_students table...")
            cursor.execute("DELETE FROM usa_students")
            students_count = cursor.rowcount
            
            self.connection.commit()
            cursor.close()
            
            logger.info(f"Successfully cleared database: {students_count} students, "
                       f"{gold_count} gold promotions, {finalists_count} finalists")
            return True
            
        except Error as e:
            logger.error(f"Failed to clear database: {e}")
            self.connection.rollback()
            return False
    
    def get_or_create_student(self, name: str, graduation_year: int, 
                             school_name: str = None, state: str = None) -> int:
        """
        Get student ID or create new student record
        
        Args:
            name: Student name
            graduation_year: Graduation year
            school_name: School name (optional)
            state: State (optional)
        
        Returns:
            student_id or None if failed
        """
        if not self.connection or not self.connection.is_connected():
            logger.error("Database not connected")
            return None
        
        try:
            cursor = self.connection.cursor()
            
            # Try to find existing student
            query = """
                SELECT id FROM usa_students 
                WHERE name = %s AND graduation_year = %s
            """
            cursor.execute(query, (name, graduation_year))
            result = cursor.fetchone()
            
            if result:
                student_id = result[0]
                
                # Update school and state if provided and not already set
                if school_name or state:
                    update_parts = []
                    update_values = []
                    
                    if school_name:
                        update_parts.append("school_name = %s")
                        update_values.append(school_name)
                    if state:
                        update_parts.append("state = %s")
                        update_values.append(state)
                    
                    update_values.append(student_id)
                    update_query = f"""
                        UPDATE usa_students 
                        SET {', '.join(update_parts)}
                        WHERE id = %s AND (school_name IS NULL OR state IS NULL)
                    """
                    cursor.execute(update_query, update_values)
                    self.connection.commit()
                
                cursor.close()
                return student_id
            else:
                # Create new student
                insert_query = """
                    INSERT INTO usa_students (name, graduation_year, school_name, state)
                    VALUES (%s, %s, %s, %s)
                """
                cursor.execute(insert_query, (name, graduation_year, school_name, state))
                self.connection.commit()
                student_id = cursor.lastrowid
                cursor.close()
                return student_id
                
        except Error as e:
            logger.error(f"Failed to get/create student: {e}")
            logger.error(f"Data: name={name}, year={graduation_year}")
            return None
    
    def insert_gold_promotion(self, student_id: int, year: int, 
                             month: str, score: int) -> bool:
        """
        Insert Gold to Platinum promotion record
        
        Args:
            student_id: Student ID
            year: Year
            month: Month (Jan, Feb, Open, Dec)
            score: Promotion score
        
        Returns:
            True if successful
        """
        if not self.connection or not self.connection.is_connected():
            logger.error("Database not connected")
            return False
        
        try:
            cursor = self.connection.cursor()
            
            # Use INSERT IGNORE to avoid duplicate key errors
            query = """
                INSERT IGNORE INTO gold_to_platinum (student_id, year, month, score)
                VALUES (%s, %s, %s, %s)
            """
            cursor.execute(query, (student_id, year, month, score))
            self.connection.commit()
            cursor.close()
            return True
            
        except Error as e:
            logger.error(f"Failed to insert gold promotion: {e}")
            return False
    
    def insert_finalist(self, student_id: int, year: int) -> bool:
        """
        Insert Finalist record
        
        Args:
            student_id: Student ID
            year: Year
        
        Returns:
            True if successful
        """
        if not self.connection or not self.connection.is_connected():
            logger.error("Database not connected")
            return False
        
        try:
            cursor = self.connection.cursor()
            
            # Use INSERT IGNORE to avoid duplicate key errors
            query = """
                INSERT IGNORE INTO finalists (student_id, year)
                VALUES (%s, %s)
            """
            cursor.execute(query, (student_id, year))
            self.connection.commit()
            cursor.close()
            return True
            
        except Error as e:
            logger.error(f"Failed to insert finalist: {e}")
            return False
    
    def batch_upsert_gold_promotions(self, gold_data: Dict[str, List[Dict]]) -> int:
        """
        Batch process Gold to Platinum promotion data
        
        Args:
            gold_data: {contest_name: [{'name': ..., 'graduation_year': ..., 'score': ...}]}
        
        Returns:
            Number of successful records
        """
        success_count = 0
        
        for contest, promotions in gold_data.items():
            # Parse contest name: e.g., "2023_jan" -> year=2023, month="Jan"
            parts = contest.split('_')
            year = int(parts[0])
            month = parts[1].capitalize()
            
            for promo in promotions:
                name = promo['name']
                grad_year = promo['graduation_year']
                score = promo['score']
                
                # Get or create student
                student_id = self.get_or_create_student(name, grad_year)
                if not student_id:
                    continue
                
                # Insert promotion record
                if self.insert_gold_promotion(student_id, year, month, score):
                    success_count += 1
        
        total = sum(len(p) for p in gold_data.values())
        logger.info(f"Gold to Platinum: Successfully processed {success_count}/{total} records")
        return success_count
    
    def batch_upsert_finalists(self, finalists_data: Dict[int, List[Dict]]) -> int:
        """
        Batch process Finalists data
        
        Args:
            finalists_data: {year: [{'name': ..., 'graduation_year': ..., 'school_name': ..., 'state': ...}]}
        
        Returns:
            Number of successful records
        """
        success_count = 0
        
        for year, finalists in finalists_data.items():
            for finalist in finalists:
                name = finalist['name']
                grad_year = finalist['graduation_year']
                school = finalist.get('school_name')
                state = finalist.get('state')
                
                # Get or create student (with school and state info)
                student_id = self.get_or_create_student(name, grad_year, school, state)
                if not student_id:
                    continue
                
                # Insert finalist record
                if self.insert_finalist(student_id, year):
                    success_count += 1
        
        total = sum(len(f) for f in finalists_data.values())
        logger.info(f"Finalists: Successfully processed {success_count}/{total} records")
        return success_count
    
    def get_student_count(self) -> int:
        """Get total number of students in database"""
        if not self.connection or not self.connection.is_connected():
            logger.error("Database not connected")
            return 0
        
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT COUNT(*) FROM usa_students")
            count = cursor.fetchone()[0]
            cursor.close()
            return count
            
        except Error as e:
            logger.error(f"Failed to query record count: {e}")
            return 0
    
    def get_finalists_count(self) -> Dict[int, int]:
        """Get number of Finalists by year"""
        if not self.connection or not self.connection.is_connected():
            logger.error("Database not connected")
            return {}
        
        try:
            cursor = self.connection.cursor()
            query = """
                SELECT year, COUNT(*) as count
                FROM finalists
                GROUP BY year
                ORDER BY year
            """
            cursor.execute(query)
            results = cursor.fetchall()
            cursor.close()
            
            counts = {year: count for year, count in results}
            return counts
            
        except Error as e:
            logger.error(f"Failed to query Finalist count: {e}")
            return {}
    
    def get_students_by_year(self, graduation_year: int) -> List[Dict]:
        """
        Query students by graduation year
        
        Args:
            graduation_year: Graduation year
        
        Returns:
            List of student records
        """
        if not self.connection or not self.connection.is_connected():
            logger.error("Database not connected")
            return []
        
        try:
            cursor = self.connection.cursor(dictionary=True)
            query = """
                SELECT s.*, 
                       GROUP_CONCAT(DISTINCT f.year ORDER BY f.year) as finalist_years
                FROM usa_students s
                LEFT JOIN finalists f ON s.id = f.student_id
                WHERE s.graduation_year = %s
                GROUP BY s.id
                ORDER BY s.name
            """
            cursor.execute(query, (graduation_year,))
            results = cursor.fetchall()
            cursor.close()
            return results
            
        except Error as e:
            logger.error(f"Failed to query data: {e}")
            return []
    
    def get_finalists(self, year: int = None) -> List[Dict]:
        """
        Get Finalists list
        
        Args:
            year: Specific year, or None for all years
        
        Returns:
            List of Finalist records
        """
        if not self.connection or not self.connection.is_connected():
            logger.error("Database not connected")
            return []
        
        try:
            cursor = self.connection.cursor(dictionary=True)
            
            if year:
                query = """
                    SELECT s.*, f.year as finalist_year
                    FROM usa_students s
                    JOIN finalists f ON s.id = f.student_id
                    WHERE f.year = %s
                    ORDER BY s.graduation_year, s.name
                """
                cursor.execute(query, (year,))
            else:
                query = """
                    SELECT s.*, f.year as finalist_year
                    FROM usa_students s
                    JOIN finalists f ON s.id = f.student_id
                    ORDER BY f.year, s.graduation_year, s.name
                """
                cursor.execute(query)
            
            results = cursor.fetchall()
            cursor.close()
            return results
            
        except Error as e:
            logger.error(f"Failed to query Finalists: {e}")
            return []
    
    def get_top_scores(self, limit: int = 10) -> List[Dict]:
        """
        Get top-scoring students
        
        Args:
            limit: Number of records to return
        
        Returns:
            List of student records
        """
        if not self.connection or not self.connection.is_connected():
            logger.error("Database not connected")
            return []
        
        try:
            cursor = self.connection.cursor(dictionary=True)
            query = """
                SELECT s.*, MAX(gp.score) as highest_score
                FROM usa_students s
                JOIN gold_to_platinum gp ON s.id = gp.student_id
                GROUP BY s.id
                ORDER BY highest_score DESC, s.graduation_year
                LIMIT %s
            """
            cursor.execute(query, (limit,))
            results = cursor.fetchall()
            cursor.close()
            return results
            
        except Error as e:
            logger.error(f"Failed to query data: {e}")
            return []
    
    def get_statistics(self) -> Dict:
        """Get database statistics"""
        if not self.connection or not self.connection.is_connected():
            logger.error("Database not connected")
            return {}
        
        try:
            cursor = self.connection.cursor(dictionary=True)
            
            # Basic statistics
            stats = {}
            cursor.execute("SELECT COUNT(*) as total FROM usa_students")
            stats['total_students'] = cursor.fetchone()['total']
            
            # Finalist statistics
            cursor.execute("SELECT COUNT(DISTINCT student_id) as count FROM finalists")
            stats['total_finalists'] = cursor.fetchone()['count']
            
            # By graduation year
            cursor.execute("""
                SELECT graduation_year, COUNT(*) as count 
                FROM usa_students 
                GROUP BY graduation_year 
                ORDER BY graduation_year
            """)
            stats['by_graduation_year'] = cursor.fetchall()
            
            cursor.close()
            return stats
            
        except Error as e:
            logger.error(f"Failed to query statistics: {e}")
            return {}


if __name__ == "__main__":
    # Test database connection
    logging.basicConfig(level=logging.INFO)
    
    db = DatabaseManager(
        host='localhost',
        database='usaco_promotions',
        user='root',
        password=''
    )
    
    if db.connect():
        stats = db.get_statistics()
        logger.info(f"Database statistics: {stats}")
        db.disconnect()
