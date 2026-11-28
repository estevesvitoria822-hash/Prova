from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from werkzeug.utils import secure_filename
from models import db, Produto, Categoria
from pathlib import Path
from uuid import uuid4
import os

rotas = Blueprint("rotas", __name__)
EXTENSOES_PERMITIDAS = {"png", "jpg", "jpeg"}


def extensao_permitida(nome):
    return "." in nome and nome.rsplit(".", 1)[1].lower() in EXTENSOES_PERMITIDAS


def salvar_imagem(arquivo):
    if not arquivo or arquivo.filename == "":
        return "padrao.png", None
    if not extensao_permitida(arquivo.filename):
        return None, "A imagem deve estar nos formatos PNG, JPG ou JPEG."
    nome_seguro = secure_filename(arquivo.filename)
    extensao = nome_seguro.rsplit(".", 1)[1].lower()
    nome_final = f"{uuid4().hex}.{extensao}"
    caminho = os.path.join(current_app.config["UPLOAD_FOLDER"], nome_final)
    arquivo.save(caminho)
    return nome_final, None


def remover_imagem(nome):
    if nome and nome != "padrao.png":
        caminho = os.path.join(current_app.config["UPLOAD_FOLDER"], nome)
        if os.path.isfile(caminho):
            os.remove(caminho)


@rotas.route("/", methods=["GET"])
def index():
    busca = request.args.get("busca", "").strip()
    consulta = Produto.query
    if busca:
        consulta = consulta.filter(Produto.nome.ilike(f"%{busca}%"))
    produtos = consulta.join(Categoria).order_by(Produto.nome.asc()).all()
    categorias = Categoria.query.order_by(Categoria.nome.asc()).all()
    return render_template("index.html", produtos=produtos, categorias=categorias, busca=busca)


@rotas.route("/salvar", methods=["POST"])
def salvar():
    nome = request.form.get("nome", "").strip()
    preco_texto = request.form.get("preco", "").strip().replace(",", ".")
    categoria_id = request.form.get("categoria_id", "").strip()

    if len(nome) < 3:
        flash("O nome do produto deve ter pelo menos 3 caracteres.", "erro")
        return redirect(url_for("rotas.index"))

    try:
        preco = float(preco_texto)
    except (ValueError, TypeError):
        flash("Informe um preço válido.", "erro")
        return redirect(url_for("rotas.index"))

    if preco <= 0:
        flash("O preço deve ser maior que zero.", "erro")
        return redirect(url_for("rotas.index"))

    categoria = db.session.get(Categoria, categoria_id) if categoria_id.isdigit() else None
    if categoria is None:
        flash("Selecione uma categoria válida.", "erro")
        return redirect(url_for("rotas.index"))

    imagem, erro = salvar_imagem(request.files.get("foto"))
    if erro:
        flash(erro, "erro")
        return redirect(url_for("rotas.index"))

    produto = Produto(nome=nome, preco=preco, imagem=imagem, categoria_id=categoria.id)
    db.session.add(produto)
    db.session.commit()
    flash("Produto cadastrado com sucesso.", "sucesso")
    return redirect(url_for("rotas.index"))


@rotas.route("/editar/<int:id>", methods=["GET", "POST"])
def editar(id):
    produto = db.get_or_404(Produto, id)
    categorias = Categoria.query.order_by(Categoria.nome.asc()).all()

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        preco_texto = request.form.get("preco", "").strip().replace(",", ".")
        categoria_id = request.form.get("categoria_id", "").strip()

        if len(nome) < 3:
            flash("O nome do produto deve ter pelo menos 3 caracteres.", "erro")
            return redirect(url_for("rotas.editar", id=id))

        try:
            preco = float(preco_texto)
        except (ValueError, TypeError):
            flash("Informe um preço válido.", "erro")
            return redirect(url_for("rotas.editar", id=id))

        if preco <= 0:
            flash("O preço deve ser maior que zero.", "erro")
            return redirect(url_for("rotas.editar", id=id))

        categoria = db.session.get(Categoria, categoria_id) if categoria_id.isdigit() else None
        if categoria is None:
            flash("Selecione uma categoria válida.", "erro")
            return redirect(url_for("rotas.editar", id=id))

        arquivo = request.files.get("foto")
        nova_imagem = produto.imagem
        if arquivo and arquivo.filename:
            imagem, erro = salvar_imagem(arquivo)
            if erro:
                flash(erro, "erro")
                return redirect(url_for("rotas.editar", id=id))
            nova_imagem = imagem

        imagem_antiga = produto.imagem
        produto.nome = nome
        produto.preco = preco
        produto.categoria_id = categoria.id
        produto.imagem = nova_imagem
        db.session.commit()

        if nova_imagem != imagem_antiga:
            remover_imagem(imagem_antiga)

        flash("Produto atualizado com sucesso.", "sucesso")
        return redirect(url_for("rotas.index"))

    return render_template("editar.html", produto=produto, categorias=categorias)


@rotas.route("/excluir/<int:id>", methods=["POST"])
def excluir(id):
    produto = db.get_or_404(Produto, id)
    imagem = produto.imagem
    db.session.delete(produto)
    db.session.commit()
    remover_imagem(imagem)
    flash("Produto excluído com sucesso.", "sucesso")
    return redirect(url_for("rotas.index"))
