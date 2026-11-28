from flask import Flask
from models import db, Categoria
from routes import rotas
import os

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///produtos.db"
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "ds1-chave-local")
app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "uploads")

db.init_app(app)
app.register_blueprint(rotas)

with app.app_context():
    db.create_all()
    if Categoria.query.count() == 0:
        db.session.add_all([
            Categoria(nome="Eletrônicos"),
            Categoria(nome="Alimentos"),
            Categoria(nome="Roupas")
        ])
        db.session.commit()

if __name__ == "__main__":
    app.run(debug=True)
