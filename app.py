from flask import Flask, render_template, request, redirect, flash, session
from db import *
import mysql.connector
import os
from werkzeug.security import generate_password_hash, check_password_hash
from config import *  # importando o arquivo config.py


#Acessar as variáveis
secret_key = SECRET_KEY   # variáveis do arquivo config.py
usuario_admin = USUARIO_ADMIN  # variáveis do arquivo config.py
senha_admin = SENHA_ADMIN   # variáveis do arquivo config.py


# Informa o tipo do app
app = Flask(__name__)
app.secret_key = secret_key

# Configurar pasta de upload
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static/uploads')

#Rota Página Inicial
@app.route('/')
def index():
    postagens = listar_post()
    return render_template('index.html', postagens=postagens)

# Rota do form de postagem
@app.route('/novopost', methods=['GET', 'POST'])
def novopost():
    if request.method == 'GET':
        return redirect('/')
    else:
        titulo = request.form['titulo'].strip()
        conteudo = request.form['conteudo'].strip()
        idUsuario = session['idUsuario']

        if not titulo or not conteudo:
            flash("Preencha todos os campos!")
            return redirect('/')
        
        post = adicionar_post(titulo, conteudo, idUsuario)

        if post:
            flash("Post realizado com sucesso!")
        else:
            flash("ERRO! Falha ao postar!")
        
        # Encaminhar para a rota da página inicial
        return redirect('/')

# Rota para editar post
@app.route('/editarpost/<int:idPost>', methods=['GET','POST'])
def editarpost(idPost):

    if 'user' not in session or 'admin' in session:
        return redirect('/')

    #checar a autoria da postagem
    with conectar() as conexao:
        cursor = conexao.cursor(dictionary=True)
        cursor.execute(f"SELECT idUsuario FROM post WHERE idPost = {idPost}")
        autor = cursor.fetchone()
        if not autor or autor['idUsuario'] != session['idUsuario']:
            print("Tentativa de acessar postagem de outra autoria ou postagem inexistente!")
            return redirect('/')

    if request.method == "GET":
        try:
            
            with conectar() as conexao:
                cursor = conexao.cursor(dictionary=True)
                cursor.execute(f"SELECT * FROM post WHERE idPost = {idPost}")
                post = cursor.fetchone()
                postagens = listar_post()
                return render_template('index.html', postagens=postagens, post=post)
            

        except mysql.connector.Error as erro:
            print(F"ERRO DE BD! Erro: {erro}")
            flash("Houve um erro! Tente mais tarde...")
            return redirect('/')
    # Gravar os dados alterados
    if request.method == "POST":
        # Pegando informações do formulário
        titulo = request.form['titulo'].strip()
        conteudo = request.form['conteudo'].strip()

        if not titulo or not conteudo:
            flash("Preencha todos os campos!")
            return redirect(f'/editarpost/{idPost}')
        sucesso = atualizar_post(titulo, conteudo, idPost)

        if sucesso:
            flash("Post alterado com sucesso!")
        else:
            flash("Falha ao alterar o post! Tente mais tarde...")
        return redirect('/')        
        

#Rota para excluir Post
@app.route('/excluirpost/<int:idPost>')
def excluirpost(idPost):
    if not session:
        print("Usuario não autorizado acessando rota excluir")
        return redirect('/')

    # 1º verificação: checar se o usuário é autor do post
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            if 'admin' not in session:
                cursor.execute(f"SELECT idUsuario FROM post WHERE idPost = {idPost}") 
                autor_post = cursor.fetchone()


                if not autor_post or autor_post['idUsuario'] != session.get('idUsuario'):
                    print("Tentativa de excluxão inválida!")
                    return redirect('/')
                
            cursor.execute(f"DELETE FROM post WHERE idPost = {idPost}")
            conexao.commit()
            flash("Post excluído com sucesso!")
            
            if 'admin' in session:
                return redirect('/dashboard')
            else:
                return redirect ('/')
        
    except mysql.connector.Error as erro:
        conexao.rollback()
        print(F"ERRO DE BD! Erro: {erro}")
        flash("Ops! Tente mais tarde...")
        return redirect('/')  

#Rota de login
@app.route('/login', methods=['GET','POST'])
def login():
     if request.method == "GET":
        return render_template('login.html')
     elif request.method == "POST":
          usuario = request.form['user'].lower() .strip()
          senha = request.form['senha'].strip()

          if not usuario or not senha:
            flash("Preencha todos os campos!")
            return redirect('/login')
        

          # 1º verificamos se o usuário é o ADM
          if usuario == usuario_admin and senha == senha_admin:
            session['admin'] = True 
            return redirect('/dashboard')
          # 2º verificar se é um usuário cadastrado
          resultado, usuario_encontrado = verificar_usuario(usuario, senha)
          if resultado:
               if usuario_encontrado['ativo'] == 0:
                   flash("Usuário bloqueado! Fale com o ADM!")
                   return redirect('/login')
               if usuario_encontrado['senha'] == '1234':
                   session['idUsuario'] = usuario_encontrado['idUsuario']
                   return render_template("nova_senha.html")


               session['idUsuario'] = usuario_encontrado['idUsuario']
               session['user'] = usuario_encontrado['user']
               session['foto'] = usuario_encontrado['foto']
               return redirect ('/')
          # 3º Nenhum usuário ou ADMIN foram encontrados
          else:
               flash("Usuário ou senha estão incorretos!")
               return redirect('/login')

          if verificar_usuario(usuario, senha):
               session['usuario'] = True; 
          else:
               flash("Usuário ou senha incorretos!")
               return redirect('/login')

#Área do(a) ADM
@app.route('/dashboard')
def dashboard():
    # Bloqueio para acessos indevidos
    if not session or "admin" not in session:
                return redirect('/')
    
    usuario = listar_usuarios()
    posts = listar_post()
    total_posts, total_usuarios = totais()
    return render_template('dashboard.html', 
                           posts=posts, 
                           usuario=usuario,
                           total_posts=total_posts,
                           total_usuarios=total_usuarios)

# Rota do Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# Rota para cadastro de usuários
@app.route('/cadastro', methods= ['GET', 'POST'])
def cadastro ():
    if request.method == 'GET':
        return render_template('cadastro.html')

    elif request.method == 'POST':
        nome = request.form ['nome'].strip()
        usuario = request.form ['user'].lower() .strip()
        senha = request.form ['senha'].strip()

        if not nome or not usuario or not senha:
            flash('Preencha todos os campos!')
            return redirect ('/cadastro')
    
        senha_hash = generate_password_hash(senha)
        foto = "placeholder.jpg" #foto padrão de perfil
        resultado, erro = adicionar_usuario (nome, usuario, senha_hash, foto)

        if resultado:
            flash("Usuário cadastro com sucesso!")
            return redirect ('/login')
        else:
            if erro.errno == 1062:
                flash("Esse user já existe. Tente outro!")
            else:
                 flash("Erro ao cadastar! Procure o suporte.")
            return redirect ('/cadastro')

# Rota para alterar o status do usuário
@app.route('/usuario/status/<int:idUsuario>')
def status_usuario(idUsuario):
    if not session:
        return redirect('/')
    
    sucesso = alterar_status(idUsuario)

    if sucesso:
        flash('Status alterados com sucesso!')
    else:
        flash("Erro na Alteração do status!")
    
    return redirect ('/dashboard')

# Rota para excluir usuários
@app.route('/usuario/excluir/<int:idUsuario>')
def excluir_usuario(idUsuario):
    if 'admin' not in session:
        return redirect('/')

    sucesso = delete_usuario(idUsuario)
    if sucesso:
        flash("Usuário excluído com sucesso!")
    else:
        flash("Erro ao excluir usuário!")
    return redirect('/dashboard')

# Rota para resetar senha
@app.route('/usuario/reset/<int:idUsuario>')
def reset(idUsuario):
    if 'admin' not in session:
        return redirect('/')
    sucesso = reset_senha(idUsuario)

    if sucesso:
        flash("Senha resetada com sucesso!")
    else:
        flash("Falha ao resetar a senha!")
    return redirect('/dashboard')

# Rota para salvar a nova senha
@app.route('/usuario/novasenha', methods=['GET','POST'])
def novasenha():
    if 'idUsuario' not in session:
        return redirect('/')
    
    if request.method == 'GET':
        return render_template('nova_senha.html')
    
    if request.method == 'POST':
        senha = request.form['senha']
        confirmacao = request.form['confirmacao'].strip()

        if not senha or not confirmacao:
            flash('Preencha corretamente as senhas!')
            return render_template('nova_senha.html')
        if senha != confirmacao:
            flash('As senha não correspondem!')
            return render_template('nova_senha.html')
        if senha == '1234':
            flash('A senha precisa ser alterada!')
            return render_template('nova_senha.html')

        senha_hash = generate_password_hash(senha)
        idUsuario = session['idUsuario']
        sucesso = alterar_senha(senha_hash, idUsuario)
        if sucesso:
            flash("Senha alterada com sucesso!")
            if 'user' in session:
                return redirect('/perfil')
            return redirect('/login')
        else:
            flash("Erro no cadastro da nova senha!")
            return render_template('nova_senha.html')

# Rota do perfil
@app.route('/perfil', methods=['GET', 'POST'])
def perfil():
    if 'user' not in session:
        return redirect('/')
    
    if request.method == 'GET':
        lista_usuarios = listar_usuarios()
        usuario = None
        for u in lista_usuarios:
            if u['idUsuario'] == session['idUsuario']:
                usuario = u
                break

        return render_template('perfil.html',
                               nome=usuario['nome'],
                               user=usuario['user'],
                               foto=usuario['foto'])
    if request.method == 'POST':
        nome = request.form['nome']
        user = request.form['user']
        foto = request.files['foto']
        idUsuario = session['idUsuario']
        nome_foto= ""

        if not nome or not user:
            flash("Os campos Nome e User não podem estar vazios!")
            return redirect('/perfil')
        if foto:
            if foto.filename == '':
                flash("Arquivo inválido!")
                return redirect('/perfil')
            extensao = foto.filename.rsplit('.',1)[-1].lower()
            if extensao not in ('png', 'jpg', 'webp'):
                flash("Extensão inválida!")
                return redirect('/perfil')
            if len(foto.read()) > 2 * 1024 * 1024:
                flash("Arquivo acima de 2MB não é aceito!")
                return redirect('/perfil')
            
            foto.seek(0) 
            
            nome_foto = f"{idUsuario}.{extensao}"
            caminho_completo = os.path.join(app.config['UPLOAD_FOLDER'], nome_foto)
            foto.save(caminho_completo)

        sucesso = editar_perfil(nome,user,nome_foto,idUsuario)
        if sucesso:
            if foto:
                foto.save(f"static/uploads/{nome_foto}")
            flash("Dados alterados com sucesso!")
        else:
            flash("Erro ao alterar os dados!")
        return redirect('/perfil')

# ERRO 404
@app.errorhandler(404)
def page_not_founded(error):
    return render_template('erro404.html'), 404

# ERRO 500 - Erros internos do servidor
@app.errorhandler(500)
def erro_interno(error):
    return render_template('erro500.html')

# sempre no final do arquivo
if __name__ == "__main__":
    app.run(debug=True)