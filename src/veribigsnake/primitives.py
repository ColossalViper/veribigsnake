"""Game command names + PRIMITIVES_TO_KEEP (commands kept in the BSExp)."""

# TODO We want to give a name to all the primitives (either here or in parser)
# Both for parsing the scene files (case insensitive) and for the names of the primitives in the regular expression
# TODO we might want to give arguments to the primitives
CMD_NEWSCENE = "newscene"
CMD_CARDADD = "cardadd"
CMD_ADDCARD = "addcard"
CMD_CARDREMOVE = "cardremove"
CMD_SETFLAG = "setflag"
CMD_ADDFLAG = "addflag"
CMD_CHANGEBACK = "changeback"
CMD_GOTOMENU = "gotomenu"
DIALOGUE = "dialogue"  # TODO we will need to parse dialogue lines into a primitive like dialogue(speaker, text) or something like that

# TODO addCard and cardAdd

# TODO gotomenu is a 0

# TODO {Goal : for later
# TODO {Actions : not used anymore, might not be necessary to parse
# TODO {EndText : not used anymore, might not be necessary to parse


# TODO We want to define a set of primitives (game commands) we are interested on. The rest of them we can ignore when building the regular expression.
# This will be used when building the regex, we include every primitive in parsing
PRIMITIVES_TO_KEEP = {
    CMD_NEWSCENE,
    CMD_CARDADD,
    CMD_ADDCARD,
    CMD_CARDREMOVE,
    CMD_SETFLAG,
    CMD_GOTOMENU,
    # We will not look at these ones, probably:
    # CMD_CHANGEBACK,
    # DIALOGUE,
}
