# tradingbot/exchange.py
import ccxt  # Install with: pip install ccxt
from .models import ExchangeConnection, DcaDealOrder
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

def get_exchange_client(connection):
    """Create authenticated exchange client"""
    exchange_class = getattr(ccxt, connection.exchange_name)
    client = exchange_class({
        'apiKey': connection.get_api_key(),
        'secret': connection.get_api_secret(),
        'enableRateLimit': True,
        'options': {
            'defaultType': 'future' if bot.mode == DcaBot.Mode.SHORT else 'spot'
        }
    })
    
    if connection.testnet:
        client.set_sandbox_mode(True)
        
    return client

def execute_bot_logic(bot, deal):
    """Main trading logic for a bot"""
    logger.info(f"Executing logic for bot #{bot.id}, deal #{deal.id}")
    
    try:
        # Get exchange connection
        conn = bot.exchange_connection
        client = get_exchange_client(conn)
        
        # Check if we need to place base order
        if not deal.base_order_placed:
            place_base_order(bot, deal, client)
        
        # Check for safety order opportunities
        check_safety_orders(bot, deal, client)
        
        # Check take profit conditions
        check_take_profit(bot, deal, client)
        
    except ccxt.NetworkError as e:
        logger.error(f"Network error for bot #{bot.id}: {str(e)}")
    except ccxt.ExchangeError as e:
        logger.error(f"Exchange error for bot #{bot.id}: {str(e)}")
        # Deactivate bot on critical errors
        if "API key" in str(e) or "permission" in str(e):
            bot.status = DcaBot.Status.ERROR
            bot.save()
    except Exception as e:
        logger.exception(f"Unexpected error for bot #{bot.id}")

def place_base_order(bot, deal, client):
    """Place the initial base order"""
    symbol = bot.pair.replace('/', '')  # Format: BTCUSDT
    order_type = 'market'
    amount = float(bot.base_order_size)
    
    # For short mode, place sell order
    side = 'sell' if bot.mode == DcaBot.Mode.SHORT else 'buy'
    
    # Place order
    order = client.create_order(
        symbol=symbol,
        type=order_type,
        side=side,
        amount=amount
    )
    
    # Save order details
    DcaDealOrder.objects.create(
        deal=deal,
        order_type=DcaDealOrder.OrderType.BASE,
        exchange_order_id=order['id'],
        amount=amount,
        price=float(order['price']),
        status=DcaDealOrder.OrderStatus.FILLED
    )
    
    # Update deal
    deal.base_order_placed = True
    deal.base_order_price = float(order['price'])
    deal.save()
    
    logger.info(f"Placed base order for deal #{deal.id}: {order['id']}")

# Similar functions would be created for:
# - check_safety_orders()
# - check_take_profit()
# - place_safety_order()
# - close_deal()