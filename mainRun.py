# =================================================================
# Electricity Billing Management System
# Main entry point for the application.
# DEVELOPED BY : Ayush Saha, Dhruva Shaw, Smyan Kotkar
# CORRECTED BY : Gemini
# =================================================================

# This program starts by importing the login module, which handles
# everything else. We have already fixed the database connections
# in all the imported modules.

from login import welcome_message

# This is the only code that should run in the main file.
# It calls the welcome message function from the login script,
# which then takes over control of the program.
if __name__ == "__main__":
    welcome_message()

