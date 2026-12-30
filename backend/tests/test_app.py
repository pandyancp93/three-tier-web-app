import unittest
from unittest.mock import MagicMock,patch
from app import app
class ApiTests(unittest.TestCase):
 def setUp(self): self.client=app.test_client()
 def test_name_required(self):
  r=self.client.post("/api/items",json={})
  self.assertEqual(r.status_code,400)
 @patch("app.db")
 def test_list_empty(self,mock_db):
  conn=MagicMock(); cursor=MagicMock()
  conn.__enter__.return_value=conn
  conn.cursor.return_value.__enter__.return_value=cursor
  cursor.fetchall.return_value=[]
  mock_db.return_value=conn
  r=self.client.get("/api/items")
  self.assertEqual(r.status_code,200)
  self.assertEqual(r.get_json(),{"items":[]})
if __name__=="__main__": unittest.main()