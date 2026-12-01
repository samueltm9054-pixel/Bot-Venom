import os
import json
import asyncio
import discord
import yt_dlp

from discord import app_commands
from discord.ext import tasks
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = os.getenv("GUILD_ID")
WELCOME_CHANNEL_ID = int(os.getenv("WELCOME_CHANNEL_ID", "0"))

TIKTOK_USERNAME = "venom_57000"
TIKTOK_CHANNEL_ID = 1577325767044632586
TIKTOK_MEMORY_FILE = "tiktok_data.json"

intents = discord.Intents.default()
intents.members = True
intents.message_content = True


class MotoBot(discord.Client):

    def __init__(self):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        guild = discord.Object(id=int(GUILD_ID))

        self.tree.copy_global_to(guild=guild)
        commands = await self.tree.sync(guild=guild)

        print("Commandes synchronisées sur le serveur !")
        print("Commandes :", [cmd.name for cmd in commands])

        surveillance_tiktok.start()


bot = MotoBot()


@bot.event
async def on_ready():
    print(f"Connecté : {bot.user}")
    print("🏍️ Le bot moto est en ligne !")


# COMMANDES DISCORD

@bot.tree.command(name="ping", description="Vérifier si le bot fonctionne")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(
        "🏍️ Vroum ! Le bot fonctionne parfaitement !"
    )


@bot.tree.command(name="help", description="Afficher les commandes disponibles")
async def help_command(interaction: discord.Interaction):
    await interaction.response.send_message(
        "🏍️ Commandes du Bot Moto :\n"
        "/ping - Vérifier le bot\n"
        "/help - Afficher les commandes\n"
        "/info - Présentation du bot"
    )


@bot.tree.command(name="info", description="Présentation du bot")
async def info(interaction: discord.Interaction):
    await interaction.response.send_message(
        "🏁 Bienvenue dans la communauté moto !"
    )


# MESSAGE DE BIENVENUE

@bot.event
async def on_member_join(member):
    channel = bot.get_channel(WELCOME_CHANNEL_ID)

    if channel:
        await channel.send(
            f"🏍️ Bienvenue {member.mention} !\n"
            "Nous sommes heureux de t'accueillir "
            "dans notre communauté moto ! 🏁"
        )
    else:
        print("Salon de bienvenue introuvable !")

@bot.tree.command(
    name="test_tiktok",
    description="Tester une notification TikTok"
)
async def test_tiktok(interaction: discord.Interaction):

    await interaction.response.defer(ephemeral=True)

    try:
        videos = await asyncio.to_thread(recuperer_videos)

        if not videos:
            await interaction.followup.send(
                "❌ Impossible de récupérer une vidéo TikTok."
            )
            return

        video = videos[0]

        video_id = video.get("id")
        lien = video.get("webpage_url") or (
            f"https://www.tiktok.com/@{TIKTOK_USERNAME}/video/{video_id}"
        )

        titre = video.get("title") or "Nouvelle vidéo TikTok !"
        miniature = video.get("thumbnail")

        embed = discord.Embed(
            title="🏍️ TEST - NOTIFICATION TIKTOK",
            description=f"**{titre}**\n\n[▶️ REGARDER LA VIDÉO]({lien})",
            color=discord.Color.dark_red()
        )

        embed.set_author(name=f"@{TIKTOK_USERNAME}")
        embed.url = lien

        if miniature:
            embed.set_image(url=miniature)

        channel = bot.get_channel(TIKTOK_CHANNEL_ID)

        if channel is None:
            channel = await bot.fetch_channel(TIKTOK_CHANNEL_ID)

        await channel.send(embed=embed)

        await interaction.followup.send(
            "✅ Notification de test envoyée dans le salon Discord !"
        )

    except Exception as erreur:
        print("Erreur test TikTok :", erreur)

        await interaction.followup.send(
            f"❌ Erreur pendant le test : {erreur}"
        )
# SURVEILLANCE TIKTOK

def recuperer_videos():
    options = {
        "quiet": True,
        "extract_flat": False,
        "playlistend": 10,
        "skip_download": True,
        "ignoreerrors": True
    }

    url = f"https://www.tiktok.com/@{TIKTOK_USERNAME}"

    with yt_dlp.YoutubeDL(options) as ydl:
        result = ydl.extract_info(url, download=False)

    if not result:
        return []

    return result.get("entries", [])


def charger_memoire():
    if os.path.exists(TIKTOK_MEMORY_FILE):
        with open(TIKTOK_MEMORY_FILE, "r", encoding="utf-8") as fichier:
            return json.load(fichier)

    return {}


def sauvegarder_memoire(video_id):
    with open(TIKTOK_MEMORY_FILE, "w", encoding="utf-8") as fichier:
        json.dump({"last_video_id": video_id}, fichier, indent=4)


@tasks.loop(minutes=5)
async def surveillance_tiktok():
    print("🔎 Vérification du compte TikTok...")

    try:
        videos = await asyncio.to_thread(recuperer_videos)

        if not videos:
            print("Aucune vidéo récupérée.")
            return

        memoire = charger_memoire()
        derniere_video = memoire.get("last_video_id")

        # Première installation : on mémorise sans annoncer les anciennes vidéos
        if not derniere_video:
            sauvegarder_memoire(videos[0].get("id"))
            print("Première installation : mémoire TikTok créée.")
            return

        nouvelles = []

        for video in videos:
            if video.get("id") == derniere_video:
                break

            nouvelles.append(video)
            
        print("DIAGNOSTIC BOT VENOM")   
        print("Mémoire actuelle :", derniere_video)
        print("Vidéos récupérées :", [v.get("id") for v in videos[:5]])
        if not nouvelles:
            print("Aucune nouvelle vidéo.")
            return

        channel = bot.get_channel(TIKTOK_CHANNEL_ID)

        if channel is None:
            channel = await bot.fetch_channel(TIKTOK_CHANNEL_ID)

        for video in reversed(nouvelles):
            video_id = video.get("id")
            lien = video.get("webpage_url") or (
                f"https://www.tiktok.com/@{TIKTOK_USERNAME}/video/{video_id}"
            )

            titre = video.get("title") or "Nouvelle vidéo TikTok !"
            miniature = video.get("thumbnail")

            embed = discord.Embed(
                title="🏍️ NOUVELLE VIDÉO TIKTOK !",
                description=f"**{titre}**\n\n[▶️ REGARDER LA VIDÉO]({lien})",
                color=discord.Color.dark_red()
            )

            embed.set_author(name=f"@{TIKTOK_USERNAME}")
            embed.url = lien

            if miniature:
                embed.set_image(url=miniature)

            await channel.send(
    content="@everyone",
    embed=embed,
    allowed_mentions=discord.AllowedMentions(everyone=True)
)

            print(f"Nouvelle vidéo envoyée : {video_id}")

        sauvegarder_memoire(videos[0].get("id"))

    except Exception as erreur:
        print("❌ Erreur surveillance TikTok :", erreur)


@surveillance_tiktok.before_loop
async def avant_surveillance():
    await bot.wait_until_ready()


# VERIFICATIONS ET DEMARRAGE

if not TOKEN:
    raise RuntimeError("Token Discord introuvable")

if not GUILD_ID:
    raise RuntimeError("Identifiant du serveur introuvable")


bot.run(TOKEN)
