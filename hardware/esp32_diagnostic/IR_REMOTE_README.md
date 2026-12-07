# Telecommande IR MILES (ESP32 Dev Module)

Sketch autonome : `ir_remote_tv/ir_remote_tv.ino`

## Branchements
| Composant | GPIO |
|---|---|
| Emetteur IR Grove | 4 |
| Bouton R1381B | 5 -> GND |
| LED + 330 ohms | 13 -> GND |

## Configuration du code IR (LG 49LF5400-ZB)
- Protocole : NEC
- Adresse : 0x20DF
- Commande Power : 0x10
- Code 32 bits : 0x20DF10EF
- Porteuse : ~38 kHz

Dans le sketch :
- `#define IR_PROTOCOL "NEC"`
- `#define IR_NEC_ADDRESS 0x20DF`
- `#define IR_NEC_COMMAND 0x10`
- `static bool irConfigured = true;`

Le code utilise `IrSender.sendNEC(0x20DF, 0x10, 0)` (API IRremote 4.x).

## Moniteur serie
Vitesse : 115200 bauds.

Messages :
```
[MILES] Systeme pret
[BOUTON] Appui detecte
[IR] Envoi commande television
[IR] Transmission terminee
[LED] Allumee
[LED] Eteinte
```

Si le code IR n'est pas configure :
```
[IR] ERREUR : code television non configure
```

## Fonctionnement
- Au repos : LED eteinte.
- Un appui : detection du bouton, envoi IR, LED allumee 2 secondes.
- Un seul envoi par appui ; pas de repetition tant que le bouton reste enfonce.

## Limites
- La compilation et l'envoi logiciel ne prouvent pas que la television s'allume.
- Le code IR doit correspondre exactement a la television.
- La puissance optique n'est pas verifiee sans recepteur.