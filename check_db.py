import sys
import os
from sqlalchemy import create_engine, inspect, text

# Add the project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pipeline.config import get_config
from pipeline.database import Lead, OutreachEmail

def check_database():
    config = get_config()
    db_url = config.database.database_url
    print(f"Checking database at: {db_url}")
    
    try:
        engine = create_engine(db_url)
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        print(f"Tables found: {tables}")
        
        if "leads" in tables:
            with engine.connect() as conn:
                result = conn.execute(text("SELECT COUNT(*) FROM leads"))
                count = result.scalar()
                print(f"Total leads in DB: {count}")
                
                if count > 0:
                    result = conn.execute(text("SELECT id, name, domain, email, pipeline_status FROM leads LIMIT 5"))
                    print("\nRecent Leads:")
                    for row in result:
                        print(row)
        else:
            print("ERROR: 'leads' table not found!")

        if "outreach_emails" in tables:
            with engine.connect() as conn:
                result = conn.execute(text("SELECT COUNT(*) FROM outreach_emails"))
                count = result.scalar()
                print(f"Total outreach emails in DB: {count}")
                
                if count > 0:
                    result = conn.execute(text("SELECT id, lead_id, subject FROM outreach_emails LIMIT 5"))
                    print("\nRecent Emails:")
                    for row in result:
                        print(row)
        else:
            print("ERROR: 'outreach_emails' table not found!")
            
    except Exception as e:
        print(f"Database error: {e}")

if __name__ == "__main__":
    check_database()
