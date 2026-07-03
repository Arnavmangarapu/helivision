"""
OLED/LCD Display Utility

Handles the initialization and byte-level communication for the display
using 4-bit mode over GPIO.
"""
import time
import RPi.GPIO as GPIO

# Disable warnings and cleanup
GPIO.setwarnings(False)
GPIO.cleanup()

# BCM GPIO Numbers (Verify These Match Your Wiring!)
LCD_RS = 9    # Register Select
LCD_E  = 11   # Enable
LCD_D4 = 14   # Data 4
LCD_D5 = 16   # Data 5
LCD_D6 = 20   # Data 6
LCD_D7 = 12   # Data 7

def lcd_init():
    """
    Initializes the LCD display in 4-bit mode and clears the screen.
    """
    GPIO.setmode(GPIO.BCM)
    GPIO.setup([LCD_RS, LCD_E, LCD_D4, LCD_D5, LCD_D6, LCD_D7], GPIO.OUT)
    
    # Basic 4-bit initialization
    time.sleep(0.05)
    lcd_byte(0x33, False)  # Initialize
    lcd_byte(0x32, False)  # Set 4-bit mode
    lcd_byte(0x28, False)  # 2 lines, 5x8 matrix
    lcd_byte(0x0C, False)  # Display ON
    lcd_byte(0x01, False)  # Clear display
    time.sleep(0.002)

def lcd_byte(bits, char_mode):
    """
    Sends a byte to the data pins.
    
    :param bits: The data/command byte to send.
    :param char_mode: True for character data, False for command.
    """
    GPIO.output(LCD_RS, char_mode)
    
    # High bits
    GPIO.output(LCD_D4, (bits >> 4) & 0x01)
    GPIO.output(LCD_D5, (bits >> 5) & 0x01)
    GPIO.output(LCD_D6, (bits >> 6) & 0x01)
    GPIO.output(LCD_D7, (bits >> 7) & 0x01)
    toggle_enable()
    
    # Low bits
    GPIO.output(LCD_D4, bits & 0x01)
    GPIO.output(LCD_D5, (bits >> 1) & 0x01)
    GPIO.output(LCD_D6, (bits >> 2) & 0x01)
    GPIO.output(LCD_D7, (bits >> 3) & 0x01)
    toggle_enable()

def toggle_enable():
    """
    Toggles the enable pin to latch the data into the LCD register.
    """
    time.sleep(0.0005)
    GPIO.output(LCD_E, True)
    time.sleep(0.0005)
    GPIO.output(LCD_E, False)
    time.sleep(0.0005)

if __name__ == "__main__":
    try:
        print("Starting test...")
        lcd_init()
        print("LCD initialized")
        
        # Line 1
        lcd_byte(0x80, False)  # Move to line 1
        lcd_byte(ord('H'), True)
        lcd_byte(ord('E'), True)
        lcd_byte(ord('L'), True)
        lcd_byte(ord('L'), True)
        lcd_byte(ord('O'), True)
        
        # Line 2
        lcd_byte(0xC0, False)  # Move to line 2
        lcd_byte(ord('W'), True)
        lcd_byte(ord('O'), True)
        lcd_byte(ord('R'), True)
        lcd_byte(ord('L'), True)
        lcd_byte(ord('D'), True)
        
        print("Test complete - check LCD with flashlight!")
        time.sleep(10)

    except Exception as e:
        print(f"Error: {str(e)}")
    finally:
        GPIO.cleanup()
        print("GPIO cleaned up")
