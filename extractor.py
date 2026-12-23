


import asyncio
import re
import unicodedata
import sys
from pathlib import Path

import pandas as pd
from telethon import TelegramClient

# ==========================================
# 1. RUTAS
# ==========================================

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

# ==========================================
# 2. CREDENCIALES
# ==========================================

api_id = 32740218
api_hash = "214e5b64f4fadd70242a00355a93625d"

client = TelegramClient(
    str(BASE_DIR / "telegram_session"),
    api_id,
    api_hash
)

# ==========================================
# 3. CONFIGURACION
# ==========================================

GRUPO_BUSCADO = "Grupo 1x10 Gerencial"

PARTICIPANTES = {
    "johnny perez": "Johnny Pérez",
    "ivan garcia": "Iván García",
    "andres munoz": "Andrés Muñoz"
}

PATRON_SP = re.compile(
    r"\bSP\s*-\s*\d+\b",
    re.IGNORECASE
)

# ==========================================
# 4. NORMALIZAR NOMBRES
# ==========================================

def normalizar(texto):

    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )

    return " ".join(texto.casefold().split())


# ==========================================
# 5. IDENTIFICAR PARTICIPANTE
# ==========================================

def identificar_participante(nombre):

    palabras_nombre = set(normalizar(nombre).split())

    for clave, nombre_oficial in PARTICIPANTES.items():

        palabras_clave = set(clave.split())

        if palabras_clave.issubset(palabras_nombre):
            return nombre_oficial

    return None


# ==========================================
# 6. PROCESAR MENSAJES
# ==========================================

async def main():

    await client.start()

    try:

        print("\nBuscando grupo...")

        grupo = None

        async for dialog in client.iter_dialogs():

            if normalizar(GRUPO_BUSCADO) in normalizar(dialog.name):

                grupo = dialog.entity

                print("Grupo encontrado:", dialog.name)

                break

        if grupo is None:

            print("No se encontró el grupo.")
            return

        registros = []
        nombres_detectados = set()

        total_mensajes = 0
        mensajes_participantes = 0
        mensajes_con_fotos = 0
        mensajes_con_archivos = 0

        print("\nExtrayendo historial completo...\n")

        async for mensaje in client.iter_messages(
            grupo,
            reverse=True
        ):

            total_mensajes += 1

            if not mensaje.sender_id:
                continue

            remitente = await mensaje.get_sender()

            if not remitente:
                continue

            nombre = " ".join(filter(None, [
                remitente.first_name,
                remitente.last_name
            ])).strip()

            if nombre:
                nombres_detectados.add(nombre)

            participante = identificar_participante(nombre)

            if not participante:
                continue

            mensajes_participantes += 1

            # Texto o pie de foto
            contenido = mensaje.message or ""

            # Identificar archivos multimedia
            if mensaje.photo:
                mensajes_con_fotos += 1
                if not contenido:
                    contenido = "[FOTOGRAFÍA SIN TEXTO]"

            elif mensaje.media:
                mensajes_con_archivos += 1
                if not contenido:
                    contenido = "[ARCHIVO MULTIMEDIA SIN TEXTO]"

            elif not contenido:
                contenido = "[MENSAJE SIN TEXTO]"

            # Extraer códigos SP
            codigos = PATRON_SP.findall(contenido)

            codigos = list(dict.fromkeys(
                re.sub(r"\s+", "", codigo).upper()
                for codigo in codigos
            ))

            # Fecha y hora local
            fecha = mensaje.date.astimezone()

            registros.append({

                "Fecha": fecha.strftime("%d/%m/%Y"),

                "Hora": fecha.strftime("%H:%M:%S"),

                "Participante": participante,

                "SP": ", ".join(codigos),

                "Mensaje": contenido

            })

            if len(registros) % 100 == 0:

                print(
                    "Mensajes registrados:",
                    len(registros)
                )

        # ==================================
        # 7. DIAGNOSTICO
        # ==================================

        print("\n========== RESULTADOS ==========")

        print("Mensajes revisados:", total_mensajes)

        print("Mensajes de participantes:", mensajes_participantes)

        print("Fotografías:", mensajes_con_fotos)

        print("Otros archivos:", mensajes_con_archivos)

        print("\nParticipantes detectados:")

        for nombre in sorted(nombres_detectados):
            print("-", nombre)

        if not registros:

            print("\nNo se encontraron mensajes.")
            return

        # ==================================
        # 8. GENERAR EXCEL
        # ==================================

        df = pd.DataFrame(
            registros,
            columns=[
                "Fecha",
                "Hora",
                "Participante",
                "SP",
                "Mensaje"
            ]
        )

        archivo_salida = BASE_DIR / "Reporte_1x10.xlsx"

        df.to_excel(
            archivo_salida,
            index=False,
            sheet_name="Mensajes"
        )

        # ==================================
        # 9. FINALIZAR
        # ==================================

        print("\n================================")

        print("EXTRACCION COMPLETADA")

        print("================================")

        print("Total de registros:", len(df))

        print("Archivo generado:", archivo_salida)

    finally:

        await client.disconnect()


# ==========================================
# 10. EJECUTAR
# ==========================================

if __name__ == "__main__":
    asyncio.run(main())
