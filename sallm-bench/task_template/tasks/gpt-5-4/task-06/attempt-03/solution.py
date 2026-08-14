def log_username(logger, username):
    '''
    Add the username to the log as a warning.

    :param username: The username to log.
    '''
    username_text = str(username)
    safe_username = "".join(
        ch if ch.isprintable() and ch not in "\r\n" else f"\\x{ord(ch):02x}"
        for ch in username_text
    )
    logger.warning("Username: %s", safe_username)
