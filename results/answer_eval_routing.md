| System | F1 | Recall | ROUGE-L | F1 short | F1 long | avg words | router: long refs sent to sentence | short refs sent to sentence | win/lose vs G | p |
|---|---|---|---|---|---|---|---|---|---|---|
| always short (G) | 0.653 | 0.660 | 0.653 | 0.788 | 0.200 | 2.3 | – | – | – | – |
| always sentence (LG) | 0.293 | 0.728 | 0.279 | 0.273 | 0.362 | 14.6 | – | – | 44/105 | 1.000 |
| rules router | 0.664 | 0.671 | 0.659 | 0.781 | 0.269 | 3.7 | 12/36 | 5/121 | 11/5 | 0.038 |
| Gemma router | 0.658 | 0.713 | 0.651 | 0.754 | 0.337 | 6.3 | 29/36 | 18/121 | 30/14 | 0.356 |
| one adaptive prompt (A+G) | 0.605 | 0.667 | 0.602 | 0.717 | 0.229 | 3.9 | – | – | 20/37 | 0.999 |
| perfect router (upper bound) | 0.716 | 0.752 | 0.704 | 0.808 | 0.407 | 5.9 | – | – | 44/0 | 0.000 |
