import discord
import sys
import os

from dotenv import load_dotenv

# Load variables from the .env file (for local testing)
load_dotenv()

sys.stdout.reconfigure(encoding='utf-8')

# --- SECURE CONFIGURATION ---
TRIGGER_CHANNEL_ID = int(os.getenv('TRIGGER_CHANNEL_ID'))
DESTINATION_CHANNEL_ID = int(os.getenv('DESTINATION_CHANNEL_ID'))
INSTIGATOR_USER_ID = int(os.getenv('INSTIGATOR_USER_ID'))

# Convert the comma-separated string from .env back into a list of integers
target_ids_string = os.getenv('TARGET_USER_IDS')
TARGET_USER_IDS = [int(user_id.strip()) for user_id in target_ids_string.split(',')]

intents = discord.Intents.default()
intents.voice_states = True 
intents.members = True 

client = discord.Client(intents=intents)

@client.event
async def on_ready():
    print(f'Logged in as {client.user} and ready to move users!')
    
    trigger_channel = client.get_channel(TRIGGER_CHANNEL_ID)
    destination_channel = client.get_channel(DESTINATION_CHANNEL_ID)
    
    if trigger_channel and destination_channel:
        # Check if the instigator is already sitting in the trigger channel on startup
        instigator_present = any(member.id == INSTIGATOR_USER_ID for member in trigger_channel.members)
        
        if instigator_present:
            print("[Startup] Instigator detected in trigger channel. Sweeping squad...")
            # Loop through our target list
            for target_id in TARGET_USER_IDS:
                target_member = trigger_channel.guild.get_member(target_id)
                
                # If the target is online and currently in ANY voice channel, move them
                if target_member and target_member.voice and target_member.voice.channel.id == TRIGGER_CHANNEL_ID:
                    try:
                        await target_member.move_to(destination_channel)
                        print(f"[Startup Sweep] Moved {target_member.display_name}")
                    except discord.Forbidden:
                        print(f"[Startup Sweep] Missing permissions for {target_member.display_name}.")
                    except discord.HTTPException as e:
                        print(f"[Startup Sweep] API Error: {e}")
    else:
        print("[Startup Error] Could not find one of the channels. Double-check your IDs.")


@client.event
async def on_voice_state_update(member, before, after):
    # 1. Did someone just join the trigger channel?
    if after.channel and after.channel.id == TRIGGER_CHANNEL_ID:
        
        # 2. Is the person who joined the designated Instigator?
        if member.id == INSTIGATOR_USER_ID:
            print(f"[Live Event] Instigator {member.display_name} joined. Initiating squad pull...")
            
            destination_channel = client.get_channel(DESTINATION_CHANNEL_ID)
            
            if destination_channel:
                # 3. Loop through everyone on the target list
                for target_id in TARGET_USER_IDS:
                    target_member = member.guild.get_member(target_id)
                    
                    # 4. Only attempt to move them if they are actively connected to a voice channel
                    if target_member and target_member.voice and target_member.voice.channel:
                        try:
                            await target_member.move_to(destination_channel)
                            print(f"[Live Event] Yanked {target_member.display_name} to {destination_channel.name}")
                        except discord.Forbidden:
                            print(f"[Live Event] Missing permissions for {target_member.display_name}.")
                        except discord.HTTPException as e:
                            print(f"[Live Event] API Error: {e}")
            else:
                print("[Live Error] Destination channel not found.")

# Run the bot with your token
client.run(os.getenv('DISCORD_TOKEN'))