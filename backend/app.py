import os
from datetime import timezone
from flask import Flask, jsonify, request
import psycopg2
from psycopg2.extras import RealDictCursor
app=Flask(__name__)
def db():
 return psycopg2.connect(host=os.getenv("DB_HOST","postgres"),port=int(os.getenv("DB_PORT","5432")),dbname=os.getenv("POSTGRES_DB","appdb"),user=os.getenv("POSTGRES_USER","appuser"),password=os.environ["POSTGRES_PASSWORD"],connect_timeout=5)
@app.get("/api/health")
def health():
 try:
  with db() as conn:
   with conn.cursor() as cur: cur.execute("SELECT 1")
  return jsonify(status="ok",database="connected"),200
 except Exception:
  app.logger.exception("Database health check failed")
  return jsonify(status="error",database="unavailable"),503
@app.get("/api/items")
def items():
 try:
  with db() as conn:
   with conn.cursor(cursor_factory=RealDictCursor) as cur:
    cur.execute("SELECT id,name,created_at FROM items ORDER BY id DESC LIMIT 100")
    rows=cur.fetchall()
  for row in rows:
   if row["created_at"].tzinfo is None: row["created_at"]=row["created_at"].replace(tzinfo=timezone.utc)
   row["created_at"]=row["created_at"].isoformat()
  return jsonify(items=rows)
 except Exception:
  app.logger.exception("Read failed")
  return jsonify(error="Unable to read items"),500
@app.post("/api/items")
def create():
 data=request.get_json(silent=True) or {}
 name=data.get("name")
 if not isinstance(name,str) or not name.strip(): return jsonify(error="A non-empty name is required"),400
 name=name.strip()
 if len(name)>200: return jsonify(error="Name must be 200 characters or fewer"),400
 try:
  with db() as conn:
   with conn.cursor(cursor_factory=RealDictCursor) as cur:
    cur.execute("INSERT INTO items(name) VALUES(%s) RETURNING id,name,created_at",(name,))
    row=cur.fetchone()
  row["created_at"]=row["created_at"].isoformat()
  return jsonify(item=row),201
 except Exception:
  app.logger.exception("Insert failed")
  return jsonify(error="Unable to save item"),500
if __name__=="__main__": app.run(host="0.0.0.0",port=5000)