from flask import Flask, render_template, request, jsonify, session
import random
import uuid
import time
from collections import deque

app = Flask(__name__)
app.secret_key = 'uno-secret-key-change-in-production'

# Store active games
games = {}

# AI player names
AI_NAMES = ["AI_Player1", "AI_Player2", "AI_Player3"]

class UNOCard:
    def __init__(self, color, value):
        self.color = color  # 'red', 'blue', 'green', 'yellow', 'wild'
        self.value = value  # 0-9, 'skip', 'reverse', 'draw2', 'wild', 'wild_draw4'
    
    def __repr__(self):
        return f"{self.color}_{self.value}"
    
    def can_play_on(self, other_card, current_color=None):
        """Check if this card can be played on another card"""
        if self.color == 'wild':
            return True
        if other_card.color == 'wild':
            return self.color == current_color
        return self.color == other_card.color or self.value == other_card.value

class UNOGame:
    def __init__(self, game_id):
        self.game_id = game_id
        self.players = []
        self.hands = {}
        self.current_player = 0
        self.direction = 1  # 1 for clockwise, -1 for counterclockwise
        self.discard_pile = []
        self.draw_pile = []
        self.current_color = None
        self.game_status = 'waiting'  # waiting, playing, finished
        self.winner = None
        self.ai_players = set()  # Track which players are AI
        
    def add_player(self, player_name, is_ai=False):
        if len(self.players) < 4 and player_name not in self.players:
            self.players.append(player_name)
            self.hands[player_name] = []
            if is_ai:
                self.ai_players.add(player_name)
            return True
        return False
    
    def is_ai_player(self, player_name):
        return player_name in self.ai_players
    
    def start_game(self):
        """Initialize and start the game"""
        if len(self.players) < 2:
            return False
        
        # Create deck
        colors = ['red', 'blue', 'green', 'yellow']
        deck = []
        
        # Number cards (0-9)
        for color in colors:
            deck.append(UNOCard(color, 0))  # One 0 per color
            for i in range(1, 10):
                deck.append(UNOCard(color, i))
                deck.append(UNOCard(color, i))  # Two of each 1-9
        
        # Action cards (skip, reverse, draw2)
        for color in colors:
            for _ in range(2):
                deck.append(UNOCard(color, 'skip'))
                deck.append(UNOCard(color, 'reverse'))
                deck.append(UNOCard(color, 'draw2'))
        
        # Wild cards
        for _ in range(4):
            deck.append(UNOCard('wild', 'wild'))
            deck.append(UNOCard('wild', 'wild_draw4'))
        
        random.shuffle(deck)
        self.draw_pile = deck
        
        # Deal 7 cards to each player
        for player in self.players:
            self.hands[player] = [self.draw_pile.pop() for _ in range(7)]
        
        # Start discard pile with a non-wild card
        while True:
            top_card = self.draw_pile.pop()
            if top_card.color != 'wild':
                self.discard_pile.append(top_card)
                self.current_color = top_card.color
                break
            else:
                self.draw_pile.insert(0, top_card)
        
        self.game_status = 'playing'
        return True
    
    def get_current_player(self):
        return self.players[self.current_player]
    
    def next_player(self):
        self.current_player = (self.current_player + self.direction) % len(self.players)
    
    def play_card(self, player_name, card_index, chosen_color=None):
        """Attempt to play a card"""
        if player_name != self.get_current_player():
            return {'success': False, 'message': 'Not your turn'}
        
        if card_index >= len(self.hands[player_name]):
            return {'success': False, 'message': 'Invalid card index'}
        
        card = self.hands[player_name][card_index]
        top_card = self.discard_pile[-1]
        
        if not card.can_play_on(top_card, self.current_color):
            return {'success': False, 'message': 'Cannot play this card'}
        
        # Remove card from hand
        played_card = self.hands[player_name].pop(card_index)
        self.discard_pile.append(played_card)
        
        # Handle special cards
        if played_card.color == 'wild':
            if chosen_color and chosen_color in ['red', 'blue', 'green', 'yellow']:
                self.current_color = chosen_color
            else:
                return {'success': False, 'message': 'Must choose a color for wild card'}
            
            if played_card.value == 'wild_draw4':
                self.next_player()
                # Draw 4 cards for next player
                for _ in range(4):
                    if self.draw_pile:
                        self.hands[self.get_current_player()].append(self.draw_pile.pop())
                    else:
                        self.reshuffle_discard()
        
        elif played_card.value == 'skip':
            self.current_color = played_card.color
            self.next_player()
        
        elif played_card.value == 'reverse':
            self.current_color = played_card.color
            self.direction *= -1
            if len(self.players) == 2:
                # In 2-player, reverse acts like skip
                self.next_player()
        
        elif played_card.value == 'draw2':
            self.current_color = played_card.color
            self.next_player()
            # Draw 2 cards for next player
            for _ in range(2):
                if self.draw_pile:
                    self.hands[self.get_current_player()].append(self.draw_pile.pop())
                else:
                    self.reshuffle_discard()
        
        else:
            self.current_color = played_card.color
        
        # Check for win
        if len(self.hands[player_name]) == 0:
            self.game_status = 'finished'
            self.winner = player_name
            return {'success': True, 'message': f'{player_name} wins!', 'game_over': True}
        
        # Check for UNO
        if len(self.hands[player_name]) == 1:
            uno_message = f'{player_name} has UNO!'
        else:
            uno_message = None
        
        # Move to next player
        self.next_player()
        
        return {
            'success': True,
            'message': 'Card played successfully',
            'uno': uno_message,
            'game_over': False
        }
    
    def draw_card(self, player_name):
        """Draw a card from the draw pile"""
        if player_name != self.get_current_player():
            return {'success': False, 'message': 'Not your turn'}
        
        if not self.draw_pile:
            self.reshuffle_discard()
        
        if self.draw_pile:
            card = self.draw_pile.pop()
            self.hands[player_name].append(card)
            return {'success': True, 'message': 'Card drawn'}
        return {'success': False, 'message': 'No cards left'}
    
    def reshuffle_discard(self):
        """Reshuffle discard pile when draw pile is empty"""
        if len(self.discard_pile) > 1:
            top_card = self.discard_pile.pop()
            random.shuffle(self.discard_pile)
            self.draw_pile = self.discard_pile
            self.discard_pile = [top_card]
    
    def get_game_state(self, player_name):
        """Get current game state for a player"""
        return {
            'game_id': self.game_id,
            'players': self.players,
            'current_player': self.get_current_player(),
            'your_hand': [{'color': card.color, 'value': str(card.value)} for card in self.hands.get(player_name, [])],
            'top_card': {'color': self.discard_pile[-1].color, 'value': str(self.discard_pile[-1].value)} if self.discard_pile else None,
            'current_color': self.current_color,
            'game_status': self.game_status,
            'winner': self.winner,
            'is_your_turn': player_name == self.get_current_player(),
            'hand_sizes': {p: len(self.hands[p]) for p in self.players},
            'ai_players': list(self.ai_players)
        }
    
    def ai_choose_color(self, ai_player_name):
        """AI chooses a color based on cards in hand"""
        hand = self.hands[ai_player_name]
        color_counts = {'red': 0, 'blue': 0, 'green': 0, 'yellow': 0}
        
        for card in hand:
            if card.color in color_counts:
                color_counts[card.color] += 1
        
        # Choose the color with most cards
        return max(color_counts, key=color_counts.get)
    
    def ai_play_turn(self, ai_player_name):
        """AI player makes a move"""
        if not self.is_ai_player(ai_player_name) or ai_player_name != self.get_current_player():
            return None
        
        hand = self.hands[ai_player_name]
        top_card = self.discard_pile[-1]
        
        # Find playable cards
        playable_cards = []
        for i, card in enumerate(hand):
            if card.can_play_on(top_card, self.current_color):
                playable_cards.append((i, card))
        
        if playable_cards:
            # Strategy: prefer action cards, then wild cards, then number cards
            # Sort by priority: action cards > wild > numbers
            def card_priority(card_tuple):
                card = card_tuple[1]
                if card.color == 'wild':
                    if card.value == 'wild_draw4':
                        return 0  # Highest priority
                    return 1
                if card.value in ['skip', 'reverse', 'draw2']:
                    return 2
                return 3
            
            playable_cards.sort(key=card_priority)
            card_index, card = playable_cards[0]
            
            # Choose color for wild cards
            chosen_color = None
            if card.color == 'wild':
                chosen_color = self.ai_choose_color(ai_player_name)
            
            result = self.play_card(ai_player_name, card_index, chosen_color)
            return result
        else:
            # Draw a card
            result = self.draw_card(ai_player_name)
            # If the drawn card can be played, play it
            if result.get('success'):
                hand = self.hands[ai_player_name]
                if hand:
                    last_card = hand[-1]
                    if last_card.can_play_on(top_card, self.current_color):
                        chosen_color = None
                        if last_card.color == 'wild':
                            chosen_color = self.ai_choose_color(ai_player_name)
                        return self.play_card(ai_player_name, len(hand) - 1, chosen_color)
            return result

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/create_game', methods=['POST'])
def create_game():
    game_id = str(uuid.uuid4())[:8]
    games[game_id] = UNOGame(game_id)
    return jsonify({'game_id': game_id})

@app.route('/join_game', methods=['POST'])
def join_game():
    data = request.json
    game_id = data.get('game_id')
    player_name = data.get('player_name')
    
    if game_id not in games:
        return jsonify({'success': False, 'message': 'Game not found'}), 404
    
    game = games[game_id]
    if game.add_player(player_name, is_ai=False):
        session['game_id'] = game_id
        session['player_name'] = player_name
        return jsonify({'success': True, 'message': 'Joined game successfully'})
    return jsonify({'success': False, 'message': 'Cannot join game'}), 400

@app.route('/add_ai_player', methods=['POST'])
def add_ai_player():
    # Try to get game_id from session first, then from request
    game_id = session.get('game_id')
    if not game_id:
        data = request.json or {}
        game_id = data.get('game_id')
    
    if not game_id or game_id not in games:
        return jsonify({'success': False, 'message': 'Game not found'}), 404
    
    game = games[game_id]
    
    # Find an available AI name
    ai_name = None
    for name in AI_NAMES:
        if name not in game.players:
            ai_name = name
            break
    
    if not ai_name:
        return jsonify({'success': False, 'message': 'No available AI slots'}), 400
    
    if game.add_player(ai_name, is_ai=True):
        return jsonify({'success': True, 'message': f'{ai_name} added', 'ai_name': ai_name})
    return jsonify({'success': False, 'message': 'Cannot add AI player'}), 400

@app.route('/start_game', methods=['POST'])
def start_game():
    game_id = session.get('game_id')
    if not game_id or game_id not in games:
        return jsonify({'success': False, 'message': 'Game not found'}), 404
    
    game = games[game_id]
    if game.start_game():
        return jsonify({'success': True, 'message': 'Game started'})
    return jsonify({'success': False, 'message': 'Need at least 2 players'}), 400

@app.route('/game_state', methods=['GET'])
def game_state():
    game_id = session.get('game_id')
    player_name = session.get('player_name')
    
    if not game_id or game_id not in games:
        return jsonify({'success': False, 'message': 'Game not found'}), 404
    
    if not player_name:
        return jsonify({'success': False, 'message': 'Not in game'}), 400
    
    game = games[game_id]
    
    # Process AI turns automatically
    if game.game_status == 'playing':
        current_player = game.get_current_player()
        if game.is_ai_player(current_player):
            # Small delay to make it feel more natural
            time.sleep(0.5)
            ai_result = game.ai_play_turn(current_player)
            if ai_result and ai_result.get('game_over'):
                # Game ended, return final state
                pass
    
    state = game.get_game_state(player_name)
    return jsonify({'success': True, 'state': state})

@app.route('/play_card', methods=['POST'])
def play_card():
    game_id = session.get('game_id')
    player_name = session.get('player_name')
    
    if not game_id or game_id not in games:
        return jsonify({'success': False, 'message': 'Game not found'}), 404
    
    data = request.json
    card_index = data.get('card_index')
    chosen_color = data.get('chosen_color')
    
    game = games[game_id]
    result = game.play_card(player_name, card_index, chosen_color)
    return jsonify(result)

@app.route('/draw_card', methods=['POST'])
def draw_card():
    game_id = session.get('game_id')
    player_name = session.get('player_name')
    
    if not game_id or game_id not in games:
        return jsonify({'success': False, 'message': 'Game not found'}), 404
    
    game = games[game_id]
    result = game.draw_card(player_name)
    return jsonify(result)

@app.route('/game')
def game():
    return render_template('game.html')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)

