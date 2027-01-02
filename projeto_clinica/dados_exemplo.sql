-- =====================================================================
--  Dados de exemplo da Clínica de Imagiologia
--
--  Pré-requisitos:
--    * as tabelas já existem (python manage.py migrate)
--    * a app Django chama-se "clinica" (tabelas clinica_*)
-- =====================================================================

-- Apagar todos os dados das tabelas da app antes de inserir.
TRUNCATE clinica_relatorio, clinica_exame, clinica_equipamento_tipos_exame, clinica_equipamento, clinica_tipoexame, clinica_medico, clinica_utente, clinica_especialidade 
RESTART IDENTITY CASCADE;

BEGIN;

-- ---------------------------------------------------------------------
-- 1. Especialidades
-- ---------------------------------------------------------------------
INSERT INTO clinica_especialidade (nome, descricao) VALUES
  ('Radiologia',   'Diagnóstico por imagem: raios-X, TAC, ressonância magnética e ecografia.'),
  ('Cardiologia',  'Diagnóstico e acompanhamento das doenças do coração e dos vasos.'),
  ('Dermatologia', 'Diagnóstico e tratamento das doenças da pele, cabelo e unhas.'),
  ('Ortopedia',    'Doenças e lesões do sistema musculoesquelético.');

-- ---------------------------------------------------------------------
-- 2. Tipos de exame
-- ---------------------------------------------------------------------
INSERT INTO clinica_tipoexame (nome, descricao, duracao_min, preco, especialidade_id)
SELECT v.nome, v.descricao, v.duracao, v.preco, e.id
FROM (VALUES
  ('Radiografia',          'Imagem de ossos e tórax por raios-X.',                      15,  25.00, 'Radiologia'),
  ('TAC',                  'Tomografia axial computorizada de alta resolução.',          30, 120.00, 'Radiologia'),
  ('Ressonância Magnética','Imagem detalhada de tecidos moles sem radiação ionizante.', 45, 220.00, 'Radiologia'),
  ('Ecografia Abdominal',  'Avaliação por ultrassons dos órgãos abdominais.',            20,  60.00, 'Radiologia'),
  ('Ecocardiograma',       'Ecografia do coração para avaliar função e estrutura.',      30,  80.00, 'Cardiologia'),
  ('Dermatoscopia',        'Observação ampliada de lesões da pele.',                     20,  45.00, 'Dermatologia'),
  ('Densitometria Óssea',  'Medição da densidade mineral dos ossos.',                    20,  50.00, 'Ortopedia')
) AS v(nome, descricao, duracao, preco, especialidade)
JOIN clinica_especialidade e ON e.nome = v.especialidade;

-- ---------------------------------------------------------------------
-- 3. Médicos (chave primária: nº de cédula)
-- ---------------------------------------------------------------------
INSERT INTO clinica_medico (n_cedula, nome, email, telefone, foto, especialidade_id)
SELECT v.cedula, v.nome, v.email, v.telefone, v.foto, e.id
FROM (VALUES
  ('45123', 'Pedro Santos',    'pedro.santos@clinica.pt',    '912000001', 'medicos/pedro_santos.png',   'Radiologia'),
  ('45124', 'Marta Oliveira',  'marta.oliveira@clinica.pt',  '912000002', 'medicos/marta_oliveira.png', 'Radiologia'),
  ('45125', 'Ana Ribeiro',     'ana.ribeiro@clinica.pt',     '912000003', 'medicos/ana_ribeiro.png',    'Dermatologia'),
  ('45126', 'João Carvalho',   'joao.carvalho@clinica.pt',   '912000004', 'medicos/joao_carvalho.png',  'Cardiologia'),
  ('45127', 'Rita Fernandes',  'rita.fernandes@clinica.pt',  '912000005', 'medicos/rita_fernandes.png', 'Ortopedia')
) AS v(cedula, nome, email, telefone, foto, especialidade)
JOIN clinica_especialidade e ON e.nome = v.especialidade;

-- ---------------------------------------------------------------------
-- 4. Utentes (chave primária: nº de utente)
--    user_id fica vazio: a conta é criada no site ao registar-se com o nº de utente.
-- ---------------------------------------------------------------------
INSERT INTO clinica_utente (n_utente, nome, data_nascimento, sexo, telefone, morada) VALUES
  ('123456789', 'Maria Silva',      '1985-03-12', 'F', '931000001', 'Rua das Flores 12, Coimbra'),
  ('234567890', 'José Costa',       '1972-07-25', 'M', '931000002', 'Av. Sá da Bandeira 45, Coimbra'),
  ('345678901', 'Ana Pereira',      '1990-11-02', 'F', '931000003', 'Rua Direita 8, Coimbra'),
  ('456789012', 'Carlos Santos',    '1968-01-30', 'M', '931000004', 'Rua da Sofia 77, Coimbra'),
  ('567890123', 'Sofia Almeida',    '2001-05-18', 'F', '931000005', 'Largo da Portagem 3, Coimbra'),
  ('678901234', 'Tiago Ferreira',   '1995-09-09', 'M', '931000006', 'Rua Ferreira Borges 21, Coimbra'),
  ('789012345', 'Fátima Rodrigues', '1979-12-21', 'F', '931000007', 'Rua do Brasil 140, Coimbra'),
  ('890123456', 'Miguel Gomes',     '1988-04-14', 'M', '931000008', 'Av. Fernão de Magalhães 90, Coimbra');

-- ---------------------------------------------------------------------
-- 5. Equipamentos
-- ---------------------------------------------------------------------
INSERT INTO clinica_equipamento (nome, fabricante, modelo, n_serie, data_aquisicao, sala, foto) VALUES
  ('Raio-X Digital',         'Siemens', 'Ysio X.pree',     'SN-RX-001', '2021-03-15', 'Sala 1',        'equipamentos/raio_x.png'),
  ('TAC Somatom',            'Siemens', 'Somatom go.Top',  'SN-TC-002', '2022-06-01', 'Sala 2',		   'equipamentos/tac.jpg'),
  ('Ressonância Magnetom',   'Siemens', 'Magnetom Altea',  'SN-RM-003', '2023-01-20', 'Sala 3',		   'equipamentos/ressonancia_magnetica.webp'),
  ('Ecógrafo Affiniti',      'Philips', 'Affiniti 70',     'SN-EC-004', '2022-09-10', 'Sala 4',		   'equipamentos/ecografo.jpg'),
  ('Ecocardiógrafo Vivid',   'GE',      'Vivid E95',       'SN-CG-005', '2021-06-15', 'Sala 5',		   'equipamentos/ecocardiografo.jpg'),
  ('Dermatoscópio DermLite', '3Gen',    'DL5',             'SN-DM-006', '2020-11-05', 'Consultório 1', 'equipamentos/dermatoscopio.jpg'),
  ('Densitómetro Lunar',     'GE',      'Prodigy',         'SN-DX-007', '2021-10-12', 'Sala 6',		   'equipamentos/densitometro.jpg');

-- Que tipos de exame cada equipamento realiza (relação N:N)
INSERT INTO clinica_equipamento_tipos_exame (equipamento_id, tipoexame_id)
SELECT eq.id, t.id
FROM (VALUES
  ('Raio-X Digital',         'Radiografia'),
  ('TAC Somatom',            'TAC'),
  ('Ressonância Magnetom',   'Ressonância Magnética'),
  ('Ecógrafo Affiniti',      'Ecografia Abdominal'),
  ('Ecocardiógrafo Vivid',   'Ecocardiograma'),
  ('Dermatoscópio DermLite', 'Dermatoscopia'),
  ('Densitómetro Lunar',     'Densitometria Óssea')
) AS v(equipamento, tipo)
JOIN clinica_equipamento eq ON eq.nome = v.equipamento
JOIN clinica_tipoexame   t  ON t.nome  = v.tipo;

-- ---------------------------------------------------------------------
-- 6. Exames
-- ---------------------------------------------------------------------
INSERT INTO clinica_exame (data, hora, estado, observacoes, imagem, utente_id, tipo_exame_id, equipamento_id)
SELECT v.data, v.hora, v.estado, v.obs, v.img, v.utente, t.id, eq.id
FROM (VALUES
  -- realizados, com relatório
  (CURRENT_DATE - 30, TIME '09:00', 'realizado', 'Sem queixas na altura do exame.',  'exames/radiografia_torax.jpeg',     '123456789', 'Radiografia',           'Raio-X Digital'),
  (CURRENT_DATE - 25, TIME '10:30', 'realizado', 'Pedido pelo médico de família.',   'exames/tac.jpg',          			'234567890', 'TAC',                   'TAC Somatom'),
  (CURRENT_DATE - 20, TIME '11:00', 'realizado', 'Acompanhamento cardiológico.',     'exames/ecocardiograma.jpg',         '345678901', 'Ecocardiograma',        'Ecocardiógrafo Vivid'),
  (CURRENT_DATE - 15, TIME '14:30', 'realizado', 'Controlo de sinal na pele.',       'exames/dermatoscopia.jpg',          '456789012', 'Dermatoscopia',         'Dermatoscópio DermLite'),
  (CURRENT_DATE - 10, TIME '09:30', 'realizado', 'Rastreio de osteoporose.',         'exames/densitometria.jpg',          '567890123', 'Densitometria Óssea',   'Densitómetro Lunar'),
  (CURRENT_DATE - 7, TIME '16:00', 'realizado', 'Dores de cabeça persistentes.',    'exames/ressonancia_magnetica.jpg',  '123456789', 'Ressonância Magnética', 'Ressonância Magnetom'),
  -- realizados, sem relatório
  (CURRENT_DATE - 3, TIME '08:30', 'realizado', 'Jejum de 6 horas cumprido.',       'exames/ecografia.jpg',   		    '678901234', 'Ecografia Abdominal',   'Ecógrafo Affiniti'),
  (CURRENT_DATE - 1, TIME '15:00', 'realizado', '',                                 'exames/radiografia_joelho.jpg',     '789012345', 'Radiografia',           'Raio-X Digital'),
  -- agendados (sem imagem)
  (CURRENT_DATE, TIME '17:00', 'agendado',  '',                                 NULL,                                '234567890', 'TAC',                   'TAC Somatom'),
  (CURRENT_DATE + 2, TIME '10:00', 'agendado',  '',                                 NULL,                                '890123456', 'Ecocardiograma',        'Ecocardiógrafo Vivid'),
  (CURRENT_DATE + 5, TIME '11:30', 'agendado',  '',                                 NULL,                                '345678901', 'Dermatoscopia',         'Dermatoscópio DermLite'),
  (CURRENT_DATE + 9, TIME '09:15', 'agendado',  '',                                 NULL,                                '456789012', 'Radiografia',           'Raio-X Digital'),
  -- cancelado (sem imagem)
  (CURRENT_DATE - 12, TIME '14:00', 'cancelado', 'Cancelado pelo utente.',           NULL,                                '567890123', 'Ressonância Magnética', 'Ressonância Magnetom')
) AS v(data, hora, estado, obs, img, utente, tipo, equipamento)
JOIN clinica_tipoexame   t  ON t.nome  = v.tipo
JOIN clinica_equipamento eq ON eq.nome = v.equipamento;

-- ---------------------------------------------------------------------
-- 7. Relatórios
-- ---------------------------------------------------------------------
INSERT INTO clinica_relatorio (data, observacoes, conclusao, medico_id, exame_id)
SELECT e.data + 1, v.obs, v.conclusao, v.medico, e.id
FROM (VALUES
  ('123456789', 'Radiografia',           'Estruturas ósseas sem alterações. Partes moles normais.',   'Sem lesões ósseas.',                         '45123'),
  ('234567890', 'TAC',                   'Sem evidência de massas ou coleções. Estruturas normais.',  'Exame sem alterações relevantes.',           '45124'),
  ('345678901', 'Ecocardiograma',        'Função sistólica preservada. Válvulas sem refluxos.',       'Ecocardiograma normal.',                     '45126'),
  ('456789012', 'Dermatoscopia',         'Lesão melanocítica com padrão regular.',                    'Lesão benigna. Vigilância anual.',           '45125'),
  ('567890123', 'Densitometria Óssea',   'T-score na coluna lombar: -1,2.',                           'Osteopenia ligeira. Reavaliar em 2 anos.',   '45127'),
  ('123456789', 'Ressonância Magnética', 'Discreta protusão discal L4-L5 sem compromisso radicular.', 'Alterações degenerativas ligeiras.',         '45124')
) AS v(utente, tipo, obs, conclusao, medico)
JOIN clinica_tipoexame t ON t.nome = v.tipo
JOIN clinica_exame     e ON e.utente_id = v.utente
                        AND e.tipo_exame_id = t.id
                        AND e.estado = 'realizado';

COMMIT;

-- ---------------------------------------------------------------------
-- Verificação do nº de registos em cada tabela
-- ---------------------------------------------------------------------
SELECT 'Especialidades' AS tabela, COUNT(*) FROM clinica_especialidade	-- 4
UNION ALL SELECT 'Tipos de exame', COUNT(*) FROM clinica_tipoexame		-- 7
UNION ALL SELECT 'Médicos',        COUNT(*) FROM clinica_medico  		-- 5
UNION ALL SELECT 'Utentes',        COUNT(*) FROM clinica_utente 		-- 8
UNION ALL SELECT 'Equipamentos',   COUNT(*) FROM clinica_equipamento    -- 7
UNION ALL SELECT 'Exames',         COUNT(*) FROM clinica_exame 			-- 13
UNION ALL SELECT 'Relatórios',     COUNT(*) FROM clinica_relatorio; 	-- 6