# P01 — Reference Data Validation

## Seed command

`python scripts/seed_reference_data.py`

## Reference records verified

### Units of Measure

| Code | Name |
|---|---|
| EA | Each |
| G | Gram |
| HOUR | Hour |
| KG | Kilogram |
| L | Litre |
| M | Metre |

### Currencies

| Code | Name |
|---|---|
| INR | Indian Rupee |
| USD | US Dollar |

## Database verification

- Units of measure: 6
- Currencies: 2
- All records active.
- All records at version 1.
- PostgreSQL readback successful.

## API update and deactivation validation

| Operation | Result |
|---|---|
| Update UOM EA | HTTP 200, version 2 |
| Update currency INR | HTTP 200, version 2 |
| Deactivate UOM G | HTTP 200, inactive, version 2 |
| Deactivate currency USD | HTTP 200, inactive, version 2 |
| GET inactive UOM G | HTTP 404 |
| GET inactive currency USD | HTTP 404 |
| List UOM references | Inactive G excluded |
| List currency references | Inactive USD excluded |

## Final PostgreSQL verification

- UOM records: 6 preserved.
- Currency records: 2 preserved.
- EA and INR: active, version 2.
- G and USD: inactive, version 2.
- Remaining references: active, version 1.
- No item/service records existed when deactivation was tested.
- Database readback confirmed updates and deactivation state.
| List currency references | Inactive USD excluded |

## Final PostgreSQL verification

- UOM records: 6 preserved.
- Currency records: 2 preserved.
- EA and INR: active, version 2.
- G and USD: inactive, version 2.
- Remaining references: active, version 1.
- No item/service records existed when deactivation was tested.
- Database readback confirmed updates and deactivation state.
