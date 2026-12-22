# Bank accounts

Standard input holds commands, one per line; every line ends with `\n`. Names are 1 to 20 ASCII letters. Amounts are written as dollars and cents with exactly two digits after the point, as in `12.05` or `0.50`, and are at most `1000000.00`.

- `deposit <name> <amount>`: adds the amount to the account. An account that does not exist yet is opened with 0.00 first.
- `withdraw <name> <amount>`: takes the amount from the account. If the account does not exist, write `no account: <name>`. If its balance is smaller than the amount, write `insufficient funds: <name>` and change nothing.
- `transfer <from> <to> <amount>`: takes the amount from the first account and adds it to the second. If one of the accounts does not exist, write `no account: <name>` for the first one, in the order from, to, that does not exist, and change nothing. Otherwise, if the balance of `from` is smaller than the amount, write `insufficient funds: <from>` and change nothing.
- `report`: writes one line `<name> <balance>` per account, in byte order of the names (`Bob` before `alice`), with the balance written like the amounts.

Example input:

```
deposit alice 100.00
deposit bob 5.50
withdraw bob 6.00
transfer alice bob 20.25
withdraw carol 1.00
report
```

Output:

```
insufficient funds: bob
no account: carol
alice 79.75
bob 25.75
```
