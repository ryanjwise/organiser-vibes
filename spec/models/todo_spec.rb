# frozen_string_literal: true

require_relative '../../app/models/todo'

RSpec.describe Todo do
  describe '.create' do
    it 'creates a new todo with valid attributes' do
      todo = Todo.create(title: 'Test Todo', description: 'Test Description', status: 'pending')

      expect(todo).not_to be_nil
      expect(todo.title).to eq('Test Todo')
      expect(todo.description).to eq('Test Description')
      expect(todo.status).to eq('pending')
      expect(todo.id).not_to be_nil
    end

    it 'creates a todo without description' do
      todo = Todo.create(title: 'Simple Todo')

      expect(todo).not_to be_nil
      expect(todo.title).to eq('Simple Todo')
      expect(todo.description).to be_nil
      expect(todo.status).to eq('pending')
    end

    it 'returns nil for invalid status' do
      todo = Todo.create(title: 'Bad Status', status: 'invalid')

      expect(todo).to be_nil
    end

    it 'creates todos with different valid statuses' do
      pending_todo = Todo.create(title: 'Pending', status: 'pending')
      in_progress_todo = Todo.create(title: 'In Progress', status: 'in_progress')
      completed_todo = Todo.create(title: 'Completed', status: 'completed')

      expect(pending_todo.status).to eq('pending')
      expect(in_progress_todo.status).to eq('in_progress')
      expect(completed_todo.status).to eq('completed')
    end
  end

  describe '.all' do
    it 'returns an empty array when no todos exist' do
      expect(Todo.all).to eq([])
    end

    it 'returns all todos in descending order by created_at' do
      first = Todo.create(title: 'First')
      second = Todo.create(title: 'Second')
      third = Todo.create(title: 'Third')

      todos = Todo.all

      expect(todos.length).to eq(3)
      expect(todos.first.title).to eq('Third')
      expect(todos.last.title).to eq('First')
    end
  end

  describe '.find' do
    it 'finds a todo by id' do
      created = Todo.create(title: 'Find Me')
      found = Todo.find(created.id)

      expect(found).not_to be_nil
      expect(found.id).to eq(created.id)
      expect(found.title).to eq('Find Me')
    end

    it 'returns nil for non-existent id' do
      expect(Todo.find(999)).to be_nil
    end
  end

  describe '#update' do
    let(:todo) { Todo.create(title: 'Original', description: 'Original Description', status: 'pending') }

    it 'updates the title' do
      result = todo.update(title: 'Updated Title')

      expect(result).to be true
      expect(todo.title).to eq('Updated Title')
      expect(todo.description).to eq('Original Description')
    end

    it 'updates the description' do
      result = todo.update(description: 'New Description')

      expect(result).to be true
      expect(todo.description).to eq('New Description')
      expect(todo.title).to eq('Original')
    end

    it 'updates the status' do
      result = todo.update(status: 'completed')

      expect(result).to be true
      expect(todo.status).to eq('completed')
    end

    it 'updates multiple attributes at once' do
      result = todo.update(
        title: 'New Title',
        description: 'New Description',
        status: 'in_progress'
      )

      expect(result).to be true
      expect(todo.title).to eq('New Title')
      expect(todo.description).to eq('New Description')
      expect(todo.status).to eq('in_progress')
    end

    it 'returns false when no updates are provided' do
      result = todo.update({})

      expect(result).to be false
    end

    it 'ignores invalid status' do
      original_status = todo.status
      todo.update(status: 'invalid_status')

      expect(todo.status).to eq(original_status)
    end
  end

  describe '#destroy' do
    it 'deletes the todo' do
      todo = Todo.create(title: 'Delete Me')
      id = todo.id

      result = todo.destroy

      expect(result).to be true
      expect(Todo.find(id)).to be_nil
    end
  end

  describe '.destroy' do
    it 'deletes a todo by id' do
      todo = Todo.create(title: 'Delete by ID')
      id = todo.id

      result = Todo.destroy(id)

      expect(result).to be true
      expect(Todo.find(id)).to be_nil
    end

    it 'returns nil for non-existent id' do
      result = Todo.destroy(999)

      expect(result).to be_nil
    end
  end

  describe 'VALID_STATUSES' do
    it 'contains the expected statuses' do
      expect(Todo::VALID_STATUSES).to eq(%w[pending in_progress completed])
    end
  end

  describe '.seed' do
    it 'creates the specified number of todos' do
      expect { Todo.seed(5) }.to change { Todo.all.count }.by(5)
    end

    it 'defaults to creating 10 todos' do
      expect { Todo.seed }.to change { Todo.all.count }.by(10)
    end

    it 'enforces minimum count of 1' do
      expect { Todo.seed(0) }.to change { Todo.all.count }.by(1)
      expect { Todo.seed(-5) }.to change { Todo.all.count }.by(1)
    end

    it 'enforces maximum count of 100' do
      result = Todo.seed(150)
      expect(result.length).to eq(100)
    end

    it 'creates todos with valid attributes' do
      todos = Todo.seed(3)

      todos.each do |todo|
        expect(todo).not_to be_nil
        expect(todo.title).not_to be_empty
        expect(Todo::VALID_STATUSES).to include(todo.status)
      end
    end

    it 'creates approximately 70% of todos with descriptions' do
      todos = Todo.seed(100)
      with_desc = todos.count { |t| t.description }

      # Allow some variance due to randomness (60-80%)
      expect(with_desc).to be_between(60, 80)
    end

    it 'returns an array of created todos' do
      result = Todo.seed(5)

      expect(result).to be_an(Array)
      expect(result.length).to eq(5)
      expect(result.first).to be_a(Todo)
    end
  end

  describe 'completed_at tracking' do
    let(:todo) { Todo.create(title: 'Test Todo', status: 'pending') }

    it 'sets completed_at when status changes to completed' do
      expect(todo.completed_at).to be_nil

      todo.update(status: 'completed')

      expect(todo.completed_at).not_to be_nil
    end

    it 'does not change completed_at when already completed' do
      todo.update(status: 'completed')
      original_completed_at = todo.completed_at

      sleep 0.1 # Small delay to ensure timestamp would differ
      todo.update(title: 'Updated Title')

      expect(todo.completed_at).to eq(original_completed_at)
    end

    it 'clears completed_at when status changes from completed to pending' do
      todo.update(status: 'completed')
      expect(todo.completed_at).not_to be_nil

      todo.update(status: 'pending')

      expect(todo.completed_at).to be_nil
    end

    it 'clears completed_at when status changes from completed to in_progress' do
      todo.update(status: 'completed')
      expect(todo.completed_at).not_to be_nil

      todo.update(status: 'in_progress')

      expect(todo.completed_at).to be_nil
    end

    it 'does not set completed_at for non-completed statuses' do
      todo.update(status: 'in_progress')

      expect(todo.completed_at).to be_nil
    end

    it 'initializes with completed_at from database' do
      todo.update(status: 'completed')
      completed_id = todo.id

      reloaded = Todo.find(completed_id)

      expect(reloaded.completed_at).not_to be_nil
      expect(reloaded.completed_at).to eq(todo.completed_at)
    end
  end

  describe '.query' do
    before do
      # Create test data
      @todo1 = Todo.create(title: 'Buy milk', description: 'Get 2% milk from store', status: 'pending')
      @todo2 = Todo.create(title: 'Write report', description: 'Quarterly financial report', status: 'in_progress')
      @todo3 = Todo.create(title: 'Call dentist', description: nil, status: 'completed')
      @todo4 = Todo.create(title: 'Fix bug #123', description: 'Critical production issue', status: 'in_progress')
    end

    context 'with search parameter' do
      it 'finds by exact ID match' do
        results = Todo.query(search: @todo1.id.to_s)

        expect(results.length).to eq(1)
        expect(results.first.id).to eq(@todo1.id)
      end

      it 'finds by partial title match' do
        results = Todo.query(search: 'report')

        expect(results.length).to eq(1)
        expect(results.first.id).to eq(@todo2.id)
      end

      it 'finds by partial description match' do
        results = Todo.query(search: 'milk')

        expect(results.any? { |t| t.id == @todo1.id }).to be true
      end

      it 'finds multiple matches' do
        results = Todo.query(search: 'bug')

        expect(results.length).to be >= 1
      end

      it 'returns empty for no matches' do
        results = Todo.query(search: 'xyznonexistent')

        expect(results).to be_empty
      end

      it 'handles nil search' do
        results = Todo.query(search: nil)

        expect(results.length).to eq(4)
      end

      it 'handles empty string search' do
        results = Todo.query(search: '')

        expect(results.length).to eq(4)
      end
    end

    context 'with status filter' do
      it 'filters by pending status' do
        results = Todo.query(status: 'pending')

        expect(results.length).to eq(1)
        expect(results.first.status).to eq('pending')
      end

      it 'filters by in_progress status' do
        results = Todo.query(status: 'in_progress')

        expect(results.length).to eq(2)
        results.each do |todo|
          expect(todo.status).to eq('in_progress')
        end
      end

      it 'filters by completed status' do
        results = Todo.query(status: 'completed')

        expect(results.length).to eq(1)
        expect(results.first.status).to eq('completed')
      end

      it 'returns all when status is "all"' do
        results = Todo.query(status: 'all')

        expect(results.length).to eq(4)
      end

      it 'returns all when status is nil' do
        results = Todo.query(status: nil)

        expect(results.length).to eq(4)
      end

      it 'ignores invalid status' do
        results = Todo.query(status: 'invalid')

        expect(results.length).to eq(4)
      end
    end

    context 'with sort options' do
      it 'sorts with smart sort (status priority)' do
        results = Todo.query(sort: :smart)

        # in_progress todos should come first, then pending, then completed
        statuses = results.map(&:status)
        in_progress_indices = statuses.each_index.select { |i| statuses[i] == 'in_progress' }
        pending_indices = statuses.each_index.select { |i| statuses[i] == 'pending' }
        completed_indices = statuses.each_index.select { |i| statuses[i] == 'completed' }

        expect(in_progress_indices.max).to be < pending_indices.min if in_progress_indices.any? && pending_indices.any?
        expect(pending_indices.max).to be < completed_indices.min if pending_indices.any? && completed_indices.any?
      end

      it 'sorts by newest first' do
        results = Todo.query(sort: :newest)

        # Should be in reverse chronological order
        expect(results.first.id).to be > results.last.id
      end

      it 'sorts by oldest first' do
        results = Todo.query(sort: :oldest)

        # Should be in chronological order
        expect(results.first.id).to be < results.last.id
      end

      it 'sorts by recently updated' do
        # Ensure todos have clearly different timestamps (SQLite CURRENT_TIMESTAMP has 1-second granularity)
        sleep 1.1

        # Update todo1 to make it most recently updated
        @todo1.update(description: 'Updated description')

        results = Todo.query(sort: :updated)

        # Most recently updated should be first
        expect(results.first.id).to eq(@todo1.id)
      end

      it 'sorts alphabetically' do
        results = Todo.query(sort: :alpha)

        # Check that titles are in alphabetical order
        titles = results.map(&:title)
        expect(titles).to eq(titles.sort)
      end

      it 'defaults to newest when sort is invalid' do
        results = Todo.query(sort: :invalid)

        # Should behave like newest
        expect(results.first.id).to be > results.last.id
      end
    end

    context 'with combined parameters' do
      it 'applies search and filter together' do
        results = Todo.query(search: 'bug', status: 'in_progress')

        expect(results.length).to eq(1)
        expect(results.first.id).to eq(@todo4.id)
      end

      it 'applies search, filter, and sort together' do
        results = Todo.query(search: 'milk', status: 'pending', sort: :alpha)

        expect(results.length).to eq(1)
        expect(results.first.id).to eq(@todo1.id)
      end

      it 'returns empty when search and filter match nothing' do
        results = Todo.query(search: 'nonexistent', status: 'completed')

        expect(results).to be_empty
      end
    end
  end
end
