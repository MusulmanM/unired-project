# SQL Queries

These queries cover the database analysis tasks requested in Task 3.

## Card Insights

```sql
SELECT card_number_hash, COUNT(*)
FROM cards_card
GROUP BY card_number_hash
HAVING COUNT(*) > 1;
```

```sql
SELECT *
FROM cards_card
WHERE status = 'active';
```

```sql
SELECT *
FROM cards_card
WHERE balance > 1000;
```

```sql
SELECT *
FROM cards_card
WHERE balance < 1000;
```

```sql
SELECT *
FROM cards_card
WHERE phone LIKE '+99850%';
```

## Transfer Usage

```sql
SELECT COUNT(DISTINCT sender_card_id) AS used_cards
FROM transfers_transfer;
```

```sql
SELECT COUNT(*) AS unused_cards
FROM cards_card c
WHERE NOT EXISTS (
  SELECT 1
  FROM transfers_transfer t
  WHERE t.sender_card_id = c.id OR t.receiver_card_id = c.id
);
```

```sql
SELECT COUNT(DISTINCT sender_phone) AS phones_with_transfers
FROM transfers_transfer
WHERE sender_phone <> '';
```
