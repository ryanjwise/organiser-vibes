Parse the count argument from the user's message (if provided) and run the rake task to seed the database with dummy todo items.

If the user provided a number (e.g., "/seed-todos 5"), run: rake 'db:seed_todos[5]'
If no number was provided, run: rake db:seed_todos (uses default of 10)
