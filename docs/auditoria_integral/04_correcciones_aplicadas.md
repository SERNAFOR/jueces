# 4. Correcciones aplicadas

Los identificadores son los de [02](02_diagnostico_inicial.md). De 76 problemas, 65 están corregidos, 4 en parte y 7 pendientes. Los 11 últimos se explican en [06](06_problemas_pendientes.md).

**«Avisa»** quiere decir que el caso ya se detecta pero no bloquea. Ocurre en 20 de los 65. Bloquear pondría en rojo repositorios hoy verdes, y `docs/VERSIONADO.md` reserva eso para una mayor nueva.

No se tocaron `semilla.lock`, su historial, `ruff.toml`, `verificar.yml`, `alerta-main.yml` ni `comun_yaml.py`. Nada está en un commit ni publicado.

## G. Motor, workflows y documentos

| Id | Archivo | Qué cambió | Prueba |
|---|---|---|---|
| G1 | `resumen.yml` | Si fallan el generador o el token, avisa y sale 0 | `test_cada_fallo_avisa_y_sale_0`, `test_con_todo_en_orden_envia_y_no_avisa` |
| G2 | `comun.py`, `correr.py` | Una función `anotacion()` escapa `%`, saltos de línea, `:` y `,` | `test_saltos_de_linea_porcentaje_y_coma` |
| G3 | `comun.py`, `correr.py` | `salida_tolerante()`: lo que la consola no admite sale como `?` | `test_un_caracter_que_no_cabe_no_tumba_al_juez`, `test_los_dos_puntos_de_entrada_la_llaman` |
| G4 | `resumir_repo.py` | `git ls-files -z` | `test_una_ruta_con_tildes_sale_como_se_llama` |
| G5 | `resumir_repo.py` | Da el motivo en vez de `{}` | `test_un_juez_sin_hallazgos_da_su_motivo` |
| G6 | `resumir_repo.py` | `SALTA` va a stderr | `test_un_repositorio_que_no_se_lee_avisa_por_stderr` |
| G7 | `docs/ERS.md` | `RF-074` a `RF-083`, «publicado en `v2.0.20`», doce jueces, y siete requisitos puestos al día | `test_el_ers_nombra_cada_regla_vigente` |
| G8 | `autotest.yml` | actionlint revisa los dos reusables | Ejecución de actionlint |
| G9 | `correr.py` | El resumen nombra la excepción de `adopta:` | Sin prueba propia: es un texto |
| G10 | `test_j05_cors.py` | Nombre correcto | `verificar_citas.py` |
| G11 | `comun.py` | `ignora_env()` reconoce la lista blanca | `test_una_lista_blanca_tambien_lo_deja_fuera`, `test_una_lista_blanca_excluye_el_env_del_contexto` |
| G12 | `j11_salud.py` | Captura también `ValueError` | `test_un_modulo_con_un_byte_nulo_se_anota_y_no_revienta` |

## A. Despliegue, identidad, CORS y configuración

| Id | Archivo | Qué cambió | Prueba |
|---|---|---|---|
| A1 | `j02` | Lee la forma larga, los rangos y el contenedor en variable. **Avisa** | `test_formas_que_no_se_leian_avisan` |
| A2 | `j05` | Lee `Middleware(CORSMiddleware, …)`. **Avisa** | `test_un_comodin_escrito_de_otra_forma_avisa` |
| A3 | `j05` | Un archivo con CORS ilegible ya no es `NO_APLICA`. **Avisa** | `test_un_archivo_con_cors_que_no_parsea_no_es_no_aplica` |
| A4 | `j01` | Con contextos acotados, avisa en vez de bloquear | `test_dockerignore_sin_env_y_contextos_acotados_avisa` |
| A5 | `j01` | `postgrest` y similares no son motores; los que llevan registro delante, **avisan** | `test_lo_que_empieza_como_un_motor_y_no_lo_es_no_bloquea`, `test_un_motor_con_registro_delante_avisa` |
| A7 | `j02` | La línea es la de la entrada; el marcador vale también con otra variable | `test_el_numero_en_una_url_anterior_no_desvia_la_linea` |
| A8 | `j05` | Lee el comodín en otras formas y el regex que acepta todo. **Avisa** | `test_un_regex_que_acepta_todo_avisa_y_uno_anclado_no` |
| A9 | `j06` | Exige la forma que lee el pipeline. **Avisa** | `test_app_port_que_el_grep_del_pipeline_no_lee_avisa` |
| A10 | `j06` | Anota lo que no sabe leer; compara sólo lo que ambos escriben | `test_ci_mas_preciso_que_la_imagen_es_la_misma_version`, `test_version_que_no_se_sabe_leer_no_es_ninguna` |
| A11 | `j06` | Ve `Dockerfile.prod` y `FROM --platform` | `test_imagenes_que_no_se_veian` |
| A12 | `j08` | `data/.env` pasa a `G8-8`, con el mensaje correcto | `test_env_dentro_de_data_esta_en_git_pero_no_llega_al_servidor` |
| A13 | `j08` | Ve variantes con dos sufijos. **Avisa** | `test_variante_con_dos_sufijos` |
| A14 | `j08` | Constante sin uso, borrada | Suite completa |
| A15 | `j08` | `**/data/`. **Avisa** | `test_data_con_doble_asterisco_avisa` |
| A16 | `j01` | Healthcheck y límite de memoria se juzgan por el dato que importa | `test_build_con_image_tambien_necesita_healthcheck`, `test_deploy_sin_limite_de_memoria_avisa` |
| A17 | `j01` | Cada lock va con su Dockerfile; se leen líneas partidas y se saltan comentarios | `test_pip_install_partido_en_lineas_se_lee`, `test_el_lock_de_otro_componente_no_cuenta` |
| A18 | `j01` | `proxy_pass` en una línea | `test_proxy_pass_en_una_sola_linea_avisa` |
| A19 | `j02` | **En parte:** sólo el comentario | No aplica |
| A20 | `j02` | Un `ports:` que no es lista no revienta | `test_ports_que_no_es_una_lista_no_revienta` |
| A23 | `j05` | Sigue el nombre con que se importa. **Avisa** | `test_un_comodin_escrito_de_otra_forma_avisa`, caso «otro nombre» |

## B. Secretos, salud, interfaz y construcción

| Id | Archivo | Qué cambió | Prueba |
|---|---|---|---|
| B1 | `j13` | Cualquier valor cuenta como redefinición | `test_redefinir_con_cualquier_valor_es_redefinir` |
| B2 | `j13` | Compara selectores | `test_apagar_agrupado_o_con_la_forma_corta_no_es_selectivo` |
| B3 | `j09` | El DSN genérico no bloquea; con una clave real, sí | `test_dsn_generico_de_la_documentacion_no_bloquea`, `test_usuario_generico_con_clave_real_sigue_bloqueando` |
| B4 | `j09` | No cruza comillas | `test_una_url_y_un_correo_en_la_misma_lista_no_son_un_dsn` |
| B5 | `j09` | Acepta `.env.<entorno>.example` y lo escanea | `test_los_ejemplos_por_entorno_son_legitimos` |
| B6 | `j11` | Reconoce `^~` y expresiones regulares | `test_otras_formas_de_location_cuentan` |
| B7 | `j11` | SQL leído del árbol sintáctico | `test_sql_crudo_en_un_comentario_no_bloquea` |
| B8 | `j11` | `build:` se busca como clave | `test_build_en_un_comentario_no_es_construir` |
| B9 | `j13`, `j11` | El marcador suprime los dos casos | `test_sin_bloque_se_puede_suprimir_con_motivo`, `test_dk5_se_suprime_en_el_compose_y_nombra_su_linea` |
| B10 | `j09` | Claves cifradas, PGP y líneas largas. **Avisa** | `test_clave_privada_cifrada_y_pgp_avisan`, `test_clave_privada_en_una_linea_muy_larga_avisa` |
| B11 | `j09` | Otras formas de asignar. **Avisa** | `test_las_formas_de_asignar_que_no_se_veian_avisan` |
| B12 | `j09` | Contraseñas con símbolos en un `.env`. **Avisa** | `test_contrasena_con_simbolos_en_un_env_example_avisa_sin_mostrarla` |
| B13 | `j09` | DSN sin usuario o con `%XX`. **Avisa** | `test_dsn_sin_usuario_o_con_porcentaje_avisa_sin_mostrar_la_clave` |
| B14 | `j09` | Compara carpetas enteras (**avisa**) y anota lo que pasa de 512 KB | `test_una_carpeta_que_termina_en_build_se_escanea`, `test_lo_que_se_salta_por_tamano_se_dice` |
| B15 | `j13` | **En parte:** cada hoja con movimiento y sin bloque avisa | `test_hoja_con_movimiento_sin_bloque_avisa_si_otra_no_la_cubre` |
| B17 | `j13` | `outline: none` sin `;`. **Avisa** | `test_outline_sin_punto_y_coma_final_avisa` |
| B19 | `j11` | Router anotado y `path=`. **Avisa** | `test_router_anotado_con_autenticacion_avisa`, `test_ruta_por_palabra_clave_se_juzga_y_solo_avisa` |
| B20 | `j11` | **En parte:** pruebas, `pip check` y `JSONResponse` sin código ya no apagan el aviso | `test_lo_que_no_es_valvula_no_apaga_el_aviso`, `test_json_response_sin_codigo_avisa` |
| B23, B24 | `j14` | El mensaje usa la fecha de siembra correcta | `test_sembrado_antes_de_la_regla`, `test_sembrado_despues_sin_adoptar_semilla` |
| B25 | `j11` | Sin el caso ajeno | `test_dk5_no_publica_un_caso_ajeno` |

## C. Semilla, código y seguridad

| Id | Archivo | Qué cambió | Prueba |
|---|---|---|---|
| C1 | `j17` | El servicio se busca bajo `services:`; el marcador vale también donde señalaba antes | `test_un_depends_on_con_el_mismo_nombre_no_es_el_servicio`, `test_el_marcador_donde_senalaba_antes_sigue_valiendo` |
| C2 | `j16` | `COD-3` respeta `maqueta:` y `ajeno:` | `test_con_maqueta_su_dominio_no_se_juzga`, `test_ajeno_tampoco_se_juzga_en_cod3` |
| C3 | `j16` | Reexportaciones, `globalThis` y `.mjs`. **Avisa** | `test_reexportar_o_llegar_por_globalthis_avisa_y_no_bloquea`, `test_un_mjs_del_dominio_avisa_y_no_bloquea` |
| C4 | `comun_auditoria`, `comun_zen` | Lo comentado no cuenta. **Avisa** | `test_un_montaje_comentado_avisa_y_no_bloquea`, `test_un_paso_comentado_no_corre_nada` |
| C5 | `comun_zen` | Valida la forma de `rules` | `test_reglas_con_otra_forma_avisan_y_no_revientan` |
| C6 | `j12` | **En parte:** `MAQ-2` no afirma nada sin índice | `test_con_el_indice_ilegible_no_se_afirma_que_no_hay_tablas` |
| C7 | `comun_semilla` | Una `fabrica:` mal escrita se dice | `test_mal_escrita_no_es_lo_mismo_que_ausente`, `test_una_fabrica_mal_escrita_se_dice` |
| C8 | `comun_semilla` | Normaliza `ajeno:` y dice cuando no casa con nada | `test_ajeno_con_punto_barra_o_comodin_excluye_de_verdad`, `test_ajeno_que_no_casa_con_nada_se_dice` |
| C9 | `j12` | Evalúa `MAQ-2` sin procedencia y descuenta los patrones de la fábrica | `test_sin_procedencia_se_juzga_igual`, `test_la_tabla_de_un_patron_de_la_fabrica_no_es_negocio` |
| C10 | `j12` | Lectura protegida | `test_una_ruta_que_no_se_puede_leer_se_anota_y_no_revienta` |
| C11 | `j16` | Admite guiones en el nombre | `test_un_caso_con_guion_en_el_nombre_tambien_cuenta` |
| C12 | `j16` | `strict` comentado no cuenta. **Avisa** | `test_strict_solo_en_un_comentario_avisa_y_no_bloquea` |
| C13 | `j17` | `SEG-3` acepta el marcador | `test_se_suprime_en_la_linea_del_lock_y_se_cuenta` |
| C14 | `REGLAS.md`, `comun_semilla` | Textos completados | Lectura; no hay prueba que compare la frase con el código |
| C15 | `comun_zen`, `comun_seguridad` | Las tres formas | `test_ruff_format_con_el_argumento_delante_es_la_misma_orden`, `test_un_requisito_por_url_no_es_el_paquete_git` |
| C16 | `comun_seguridad`, `j17` | `cap_add` con `ALL`. **Avisa** | `test_cap_add_all_devuelve_las_capacidades_y_avisa` |

## Problemas que aparecieron al corregir

| Problema | Qué se hizo |
|---|---|
| G12 (byte nulo en Python 3.10) se vio al mover la lectura de `j11` al árbol sintáctico. Ya existía en `ffeb9d8`, y por eso está en el inventario | Corregido |
| C16 y A23 eran riesgos sin comprobar y resultaron errores | Corregidos |
| Normalizar `ajeno:` (C8) escondía el `tsconfig` del frontend y creaba un bloqueo nuevo | Evitado: `strict` se busca en el índice entero. `test_ajeno_sobre_el_frontend_no_esconde_su_tsconfig` |
| Cruzar `UI-3` entre hojas (B16) dio 19 avisos, y el que se revisó era falso | Retirado, queda pendiente |
| Exigir ruta de salud en el healthcheck (B22) dio 29 avisos | Retirado, queda pendiente |

## Otros archivos

- `README.md`: dice cuándo sale 1 el modo `advisory`.
- `docs/VERSIONADO.md`: entrada «Sin publicar, 2026-12-27», sin número ni tag.
- `CLAUDE.md`: nombra la prueba nueva y los dos reusables.
- `docs/auditoria_integral/verificar_citas.py`: la herramienta de citas de [01](01_metodologia.md).
