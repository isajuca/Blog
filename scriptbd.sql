DROP DATABASE IF EXISTS blog__isa
CREATE DATABASE blog__isa;


USE blog__isa;

CREATE TABLE usuario(
    idUsuario INT PRIMARY KEY AUTO_INCREMENT, 
    nome VARCHAR(50) NOT NULL,
    user VARCHAR(30) NOT NULL UNIQUE,
    senha VARCHAR(255) NOT NULL,
    foto VARCHAR(100),
    dataCadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ativo BOOLEAN NOT NULL DEFAULT 1
);

CREATE TABLE post (
    idPost INT PRIMARY KEY AUTO_INCREMENT,
    titulo VARCHAR(50) NOT NULL, 
    conteudo TEXT NOT NULL, 
    dataPost TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    idUsuario INT,
    FOREIGN KEY (idUsuario) REFERENCES usuario(idUsuario)
    ON DELETE CASCADE
);


alter table usuario
add ativo boolean not null default 1; 

CREATE VIEW vw_total_posts AS
SELECT
    COUNT(*) AS totalPosts
FROM post p
JOIN usuario u ON p.idUsuario = u.idUsuario
WHERE u.ativo = 1;

CREATE VIEW vw_usuarios AS
SELECT
    COUNT(*) AS totalUsuarios
FROM usuario
WHERE ativo = 1;