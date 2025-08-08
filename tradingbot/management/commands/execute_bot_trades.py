# tradingbot/management/commands/execute_bot_trades.py
from django.core.management.base import BaseCommand
from tradingbot.models import DcaBot, DcaDeal
from tradingbot.exchange import execute_bot_logic  # We'll create this next
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Executes trades for active DCA bots'

    def handle(self, *args, **options):
        active_bots = DcaBot.objects.filter(status=DcaBot.Status.ACTIVE)
        
        if not active_bots:
            logger.info("No active bots found")
            return
        
        logger.info(f"Processing {active_bots.count()} active bots")
        
        for bot in active_bots:
            try:
                # Get active deal or create new one
                deal = bot.deals.filter(status=DcaDeal.Status.ACTIVE).first()
                if not deal:
                    deal = DcaDeal.objects.create(bot=bot, status=DcaDeal.Status.ACTIVE)
                
                # Execute bot logic
                execute_bot_logic(bot, deal)
                
            except Exception as e:
                logger.error(f"Error processing bot #{bot.id}: {str(e)}")