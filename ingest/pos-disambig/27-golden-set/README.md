# #27: 200er PoS Golden Set (Blind-Annotation für KZW/Team)

Erzeugt am 2026-12-17 mit `scripts/ingest/pos-disambig/build-27-golden-set.py --extract --seed 20261217`. Am Korpus ist nichts geändert.

- **Belege:** 200 aus 175 verschiedenen Texten (max. 3 je Sigle)
- **Gate (`docs/POS-TAGSET.md §6.3`):** Jedes Modell und jeder Prompt muss vor dem ersten produktiven K4-Batch mindestens **95 % Agreement** auf diesem Golden Set erreichen.
- **Auswertung nach Ausfüllen von `gold_pos`:** `python scripts/ingest/pos-disambig/build-27-golden-set.py --eval <ergebnis.tsv>`

## Verteilung nach Stratum

- `K4:ADJ ADV`: 18 (Soll: 18)
- `K4:DET CNJ`: 18 (Soll: 18)
- `K4:VRB VEX`: 16 (Soll: 16)
- `K4:ADV CNJ`: 12 (Soll: 12)
- `K4:ADV PRP`: 12 (Soll: 12)
- `K4:NOM ADJ`: 12 (Soll: 12)
- `K4:VRB VEM`: 10 (Soll: 10)
- `K4:DET NUM`: 8 (Soll: 8)
- `K4:NOM VRB`: 8 (Soll: 8)
- `K4:NEG_COMP`: 6 (Soll: 6)
- `K5:CNJ_und_oder`: 10 (Soll: 10)
- `K5:CNJ_als_wie`: 10 (Soll: 10)
- `K5:CNJ_denne_doch`: 10 (Soll: 10)
- `K5:CNJ_wan_ob_rest`: 10 (Soll: 10)
- `K6:neg_niht`: 5 (Soll: 5)
- `K6:neg_ane`: 5 (Soll: 5)
- `K6:sant`: 5 (Soll: 5)
- `K6:vuer_war`: 5 (Soll: 5)
- `K6:war_was_wie`: 5 (Soll: 5)
- `S:contraction`: 8 (Soll: 8)
- `S:substantivierung`: 7 (Soll: 7)
