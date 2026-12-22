# line-up

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/line-up` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 19

## Behavior

`customer_sentence(name: string, number: s64) -> string` gives "<name>, you are the <number><suffix> customer we serve today. Thank you!" where the suffix is "st" for numbers ending in 1, "nd" for numbers ending in 2, "rd" for numbers ending in 3, and "th" for all others, except that numbers ending in 11, 12 or 13 take "th". The numbers used are from 1 to 999.

## Cases

The exercise's 19 test cases, each a name, a number and the expected sentence: Gianna 4 "Gianna, you are the 4th customer we serve today. Thank you!"; Maarten 9 "Maarten, you are the 9th customer we serve today. Thank you!"; Petronila 5 "Petronila, you are the 5th customer we serve today. Thank you!"; Attakullakulla 6 "Attakullakulla, you are the 6th customer we serve today. Thank you!"; Kate 7 "Kate, you are the 7th customer we serve today. Thank you!"; Maximiliano 8 "Maximiliano, you are the 8th customer we serve today. Thank you!"; Mary 1 "Mary, you are the 1st customer we serve today. Thank you!"; Haruto 2 "Haruto, you are the 2nd customer we serve today. Thank you!"; Henriette 3 "Henriette, you are the 3rd customer we serve today. Thank you!"; Alvarez 10 "Alvarez, you are the 10th customer we serve today. Thank you!"; Jacqueline 11 "Jacqueline, you are the 11th customer we serve today. Thank you!"; Juan 12 "Juan, you are the 12th customer we serve today. Thank you!"; Patricia 13 "Patricia, you are the 13th customer we serve today. Thank you!"; Washi 21 "Washi, you are the 21st customer we serve today. Thank you!"; Nayra 62 "Nayra, you are the 62nd customer we serve today. Thank you!"; John 100 "John, you are the 100th customer we serve today. Thank you!"; Zeinab 101 "Zeinab, you are the 101st customer we serve today. Thank you!"; Knud 112 "Knud, you are the 112th customer we serve today. Thank you!"; Yma 123 "Yma, you are the 123rd customer we serve today. Thank you!".

## Output

`main` runs every case, prints several customer sentences, then `line-up: 19 tests passed`.