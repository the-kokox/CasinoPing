
import discord
import os
import re
import threading
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask

# Cargar configuración
load_dotenv(Path(__file__).with_name(".env"))

TOKEN = os.getenv("DISCORD_TOKEN")
UNBELIEVABOAT_ID = int(os.getenv("UNBELIEVABOAT_ID"))
CHANNEL_ID = int(os.getenv("CHANNEL_ID"))

# Objetos y roles
ITEMS = {
    "noche en transilvania": [
        int(os.getenv("ROLE_TRANSILVANIA"))
    ],
    "mute 5 minutos a cualquiera": [
        int(os.getenv("ROLE_MUTE_1")),
        int(os.getenv("ROLE_MUTE_2"))
    ],
    "helper": [
        int(os.getenv("ROLE_HELPER"))
    ]
}

# Servidor HTTP para Render
app = Flask(__name__)

@app.route("/")
def home():
    return "CasinoPing activo", 200

@app.route("/health")
def health():
    return "OK", 200

def iniciar_servidor():
    port = int(os.environ.get("PORT", 10000))
    app.run(
        host="0.0.0.0",
        port=port,
        use_reloader=False
    )

# Configuración Discord
intents = discord.Intents.default()
intents.message_content = True

bot = discord.Client(intents=intents)

# Extraer texto de Components V2
def extraer_texto(componentes):
    textos = []

    for componente in componentes:
        contenido = getattr(componente, "content", None)

        if contenido:
            textos.append(str(contenido))

        hijos = getattr(componente, "children", [])

        if hijos:
            textos.extend(extraer_texto(hijos))

    return " ".join(textos)


@bot.event
async def on_ready():
    print("----------------------------------")
    print(f"Conectado como: {bot.user}")
    print("Esperando objetos del casino...")
    print("----------------------------------")


@bot.event
async def on_message(message):

    # Comprobar autor
    if message.author.id != UNBELIEVABOAT_ID:
        return

    # Comprobar canal
    if message.channel.id != CHANNEL_ID:
        return

    print("\n===== MENSAJE RECIBIDO =====")

    # Recopilar texto
    textos = [message.content or ""]

    # Leer embeds
    for embed in message.embeds:
        if embed.title:
            textos.append(embed.title)

        if embed.description:
            textos.append(embed.description)

        for field in embed.fields:
            textos.append(field.name)
            textos.append(field.value)

    # Leer Components V2
    textos.append(extraer_texto(message.components))

    texto = " ".join(textos).lower()

    # Eliminar espacios entre caracteres
    texto_normalizado = re.sub(r"\s+", "", texto)

    print("Texto normalizado:", texto_normalizado)

    # Ignorar catálogo
    if "###storeclickabuttonbelowtoinstantlybuyanitem" in texto_normalizado:
        print("Mensaje ignorado: catálogo de la tienda.")
        return

    # Ignorar confirmaciones de compra
    if "youhavebought" in texto_normalizado:
        print("Mensaje ignorado: confirmación de compra.")
        return

    # Detectar objetos
    for nombre_item, role_ids in ITEMS.items():

        nombre_normalizado = re.sub(
            r"\s+", "", nombre_item.lower()
        )

        detectar = nombre_normalizado in texto_normalizado

        # Noche en Transilvania: detectar mención del rol
        if nombre_item == "noche en transilvania":
            detectar = f"<@&{role_ids[0]}>" in texto_normalizado

        if not detectar:
            continue

        print(f"Objeto detectado: {nombre_item}")

        if message.guild is None:
            print("Error: no se encontró el servidor.")
            return

        # Obtener roles
        roles = [
            message.guild.get_role(role_id)
            for role_id in role_ids
        ]

        roles = [role for role in roles if role is not None]

        if not roles:
            print("No se encontraron los roles.")
            return

        menciones = " ".join(role.mention for role in roles)

        # Enviar ping
        await message.channel.send(
            f"{menciones} ¡Se ha utilizado tu objeto del casino!",
            allowed_mentions=discord.AllowedMentions(
                roles=roles,
                users=False,
                everyone=False
            )
        )

        print("¡PING ENVIADO CORRECTAMENTE!")
        return


# Iniciar servidor web y bot
if __name__ == "__main__":
    threading.Thread(
        target=iniciar_servidor,
        daemon=True
    ).start()

    if not TOKEN:
        raise ValueError("Falta DISCORD_TOKEN en las variables de entorno.")

    bot.run(TOKEN)
