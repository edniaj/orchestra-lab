# Offline racks · rack firmware 4

The farm rents one slot per machine name inside a studio. We save our boot ID to the spool and send both headers even on reconnect. The station can restart at any point between requests. We retry a lost claim reply with the same boot. We expect the exact current assignment, including its present expiry, even if the local capabilities probe is still empty. A different boot on that machine gets an empty assignment until the old slot closes. There is no takeover signal. Claims never add time.

Our slot begins at dispatch. A pulse resets the remaining rental time to the job TTL. Two pulses stamped at the same second count once. Files and finish receipts don't renew a rental. At the expiry second we have already lost the slot, including if the station hasn't run a sweep. Error and complete renders release the machine immediately.

Unknown runs, a different machine or boot and late writes all return 409. The spool recognizes stored acknowledgements separately. An invalid packet returns 400. The station stamps X-Tick with elapsed whole seconds since the start of this production. All requests within a studio are serialized and stamps on writes never go backward. A shift can last several days.
