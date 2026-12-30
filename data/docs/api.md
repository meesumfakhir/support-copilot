# API
The API rate limit is 100 requests per minute per key.

A 429 response means the rate limit was exceeded; retry after the Retry-After header.

## Pagination and errors
List endpoints return 50 records per page by default and at most 200.

A 401 response means the key is missing or invalid.

A 503 response means the service is under maintenance.

## Keys
A rotated key keeps working for 24 hours.
