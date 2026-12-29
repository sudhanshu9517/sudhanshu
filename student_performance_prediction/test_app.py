import os, re, tempfile, unittest
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
from app import app, FIELDS

def token(c, url):
    return re.search(r'name="csrf" value="(\w+)"', c.get(url).get_data(as_text=True)).group(1)

class AppTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()
        r = self.c.post("/login", data={"csrf": token(self.c, "/login"), "username": "admin", "password": "admin123"})
        self.assertEqual(r.status_code, 302)

    def test_protection(self):
        self.assertEqual(app.test_client().get("/students").status_code, 302)
        self.assertEqual(self.c.post("/students/new", data={}).status_code, 400)

    def test_pages(self):
        for url in ["/", "/students", "/students?risk=High&q=demo", "/?department=CSE&semester=2", "/students/1", "/students/1/edit"]:
            self.assertEqual(self.c.get(url).status_code, 200, url)
        self.assertTrue(self.c.get("/students/1/report.pdf").data.startswith(b"%PDF"))

    def test_add_edit_delete(self):
        html = self.c.get("/students/new").get_data(as_text=True)
        self.assertIsNone(re.search(r'name="name"[^>]*type="number"', html))
        data = {n: str(lo if lo is not None else "x") for n, _, _, lo, _ in FIELDS}
        data.update(student_id="TEST-1", name="Test Student", csrf=token(self.c, "/students/new"))
        r = self.c.post("/students/new", data=data)
        self.assertEqual(r.status_code, 302)
        url = r.headers["Location"]
        self.assertIn("High risk", self.c.get(url).get_data(as_text=True))
        data["attendance"] = "90"
        self.assertEqual(self.c.post(url + "/edit", data=data).status_code, 302)
        self.assertEqual(self.c.post(url + "/delete", data={"csrf": data["csrf"]}).status_code, 302)
        self.assertEqual(self.c.get(url).status_code, 404)

if __name__ == "__main__":
    unittest.main()
