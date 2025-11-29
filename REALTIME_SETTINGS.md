# Real-Time Settings Implementation

## Overview
Successfully implemented real-time settings synchronization between the backend admin panel and the Pygame user application. Settings changes made in the backend are now automatically reflected in the user app without requiring a restart.

## Changes Made

### Backend (app.py)

#### 1. New API Endpoint: `/api/settings`
- **Purpose**: Expose game settings as JSON for client consumption
- **Returns**:
  - `round_duration`: Time per betting round (seconds)
  - `red_probability`, `green_probability`, `violet_probability`: Color outcome chances
  - `red_multiplier`, `green_multiplier`, `violet_multiplier`: Payout rates
  - `min_bet`, `max_bet`: Betting limits
  - `game_active`: Whether game is currently active

### Frontend (main.py)

#### 2. Game Class Enhancements

**New Attributes:**
```python
self.red_multiplier = 2.0
self.green_multiplier = 2.0
self.violet_multiplier = 4.5
self.min_bet = 10
self.max_bet = 10000
self.game_active = True
self.last_settings_poll = 0
```

**New Method: `fetch_settings()`**
- Fetches current settings from `/api/settings` endpoint
- Updates multiplier values
- Updates button labels to show current multipliers
- Called on initialization and every 5 seconds

**Modified Methods:**

1. **`__init__()`**
   - Calls `fetch_settings()` on startup
   - Uses dynamic multipliers in button labels
   - Example: `Button(..., f"Red ({self.red_multiplier}x)")`

2. **`update()`**
   - Polls settings every 5 seconds
   - Ensures real-time synchronization with backend

3. **`check_win()`**
   - Uses dynamic multipliers for payout calculation
   - Red wins: `bet_amount * self.red_multiplier`
   - Green wins: `bet_amount * self.green_multiplier`
   - Violet wins: `bet_amount * self.violet_multiplier`

4. **`handle_event()`**
   - Validates bets against `min_bet` and `max_bet`
   - Shows appropriate error messages for invalid amounts

5. **`draw()`**
   - Displays "GAME PAUSED" overlay when `game_active = False`
   - Semi-transparent black overlay with centered message

## Features

### ✅ Real-Time Updates (Every 5 seconds)
- Multiplier changes
- Betting limit changes
- Game active/paused status

### ✅ Dynamic Button Labels
- Buttons automatically update to show current multipliers
- Example: "Red (2x)" → "Red (3x)" when multiplier changes

### ✅ Betting Validation
- Minimum bet enforcement
- Maximum bet enforcement
- Clear error messages for invalid bets

### ✅ Game Pause Feature
- Visual overlay when game is paused
- Prevents confusion about game status
- Can be toggled from backend settings

### ✅ Accurate Payouts
- Always uses latest multiplier values
- No need to restart app for payout changes

## Usage Flow

1. **Admin** opens backend settings page (`http://localhost:5000/settings`)
2. **Admin** changes multipliers (e.g., Red: 2x → 3x)
3. **Admin** clicks "Save Settings"
4. **Within 5 seconds**, all connected Pygame clients:
   - Fetch new settings
   - Update button labels
   - Apply new multipliers to future bets
   - Enforce new betting limits

## Testing Scenarios

### Scenario 1: Change Multipliers
1. Set Violet multiplier to 10x in backend
2. Wait 5 seconds
3. Observe button label changes to "Violet (10x)"
4. Place bet and win - payout is 10x

### Scenario 2: Adjust Betting Limits
1. Set min_bet to 50, max_bet to 5000
2. Wait 5 seconds
3. Try betting 20 - Error: "Minimum bet is $50!"
4. Try betting 10000 - Error: "Maximum bet is $5000!"

### Scenario 3: Pause Game
1. Uncheck "Game Active" in backend
2. Save settings
3. Wait 5 seconds
4. Pygame shows "GAME PAUSED" overlay

## Technical Details

### Polling Interval
- **Settings**: Every 5 seconds
- **Game State**: Every 1 second
- **History**: Every 10 seconds (or on period change)

### Error Handling
- Graceful fallback to defaults if API fails
- Console logging for debugging
- No crashes on connection errors

### Performance
- Minimal overhead (one HTTP request per 5 seconds)
- Settings cached between polls
- No impact on game responsiveness

## Benefits

1. **No Restart Required**: Changes apply without closing the app
2. **Consistent Experience**: All players get same settings simultaneously
3. **Easy Testing**: Quickly test different configurations
4. **Live Events**: Can run special promotions with higher multipliers
5. **Emergency Control**: Can pause game instantly if needed

## Future Enhancements

Potential additions:
- Settings change notifications (toast messages)
- Settings history/audit log
- Per-user multiplier overrides
- Scheduled settings changes
- A/B testing different configurations
