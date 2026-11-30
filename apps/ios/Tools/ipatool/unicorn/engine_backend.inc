/* Library identity is compiled with the actual TCG backend flags. */
int uc_ipa_uses_tci(void) {
#ifdef CONFIG_TCG_INTERPRETER
    return 1;
#else
    return 0;
#endif
}
