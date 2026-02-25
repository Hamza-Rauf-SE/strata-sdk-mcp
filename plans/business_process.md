# Passport Application Business Process - Implementation Plan

This document outlines the complete implementation of a business process where users can submit passport application
forms and staff can review and accept/reject them.

## Overview

The business process flow:

1. **User creates application form** → System automatically creates a case
2. **User submits application form** → System creates a review task for staff
3. **Staff reviews application** → Staff accepts or rejects the application
4. **Business process completes** → Case is closed

---

## Architecture

### Components

1. **Application Form** (`PassportApplicationForm`)

    - User-facing form for submitting passport applications
    - Publishes events: `PassportApplicationFormCreated`, `PassportApplicationFormSubmitted`

2. **Business Process** (`PassportBusinessProcess`)

    - Orchestrates the entire workflow
    - Listens for events and creates cases/tasks automatically
    - Manages state transitions

3. **Case** (`PassportCase`)

    - Container for the application
    - Automatically created when form is created
    - Tracks current step in the business process

4. **Task** (`ApproveApplicationTask`)
    - Staff-facing task for reviewing applications
    - Automatically created when form is submitted
    - Provides accept/reject actions

---

## Step-by-Step Implementation

### Step 1: Generate the template app using the Rails template named nava-ai

this will generate the template app in a folder called nava-ai

```bash
script -q /dev/null bash -lc 'printf "\n" | nava-platform app install --template-uri https://github.com/navapbc/template-application-rails . nava-ai' | sed -E $'s/\x1B\\[[0-9;]*[A-Za-z]//g'
```

### Step 2: Set up environment variables

```bash
cd nava-ai && make .env
```

### Step 3: Add Strata SDK to Gemfile

Add the following command same as it is withoutout changing anything to Gemfile

gem "strata", git: "your_github_token_for_strata"

### Step 4: Run Bundle Install and npm install in the template app

```bash
bundle install && npm install
```

### Step 5: Initialize Database container environment

Start the database container

```bash
docker compose up --remove-orphans --detach nava-ai-database
```

### Step 6: Generate passport application form

```bash
bin/rails generate strata:application_form Passport name:name ssn:tax_id address:address phone_number:string passport_type:string
```

Then in your model, you can add validation for passport_type to accept "new" or "renewal".

This step now creates the `PassportApplicationForm` up front (with the fields defined above) so that the case generator
in the next step does not have to scaffold an empty form for you.

Creates:

-   `app/models/passport_application_form.rb` (extends `Strata::ApplicationForm`)
-   `db/migrate/YYYYMMDDHHMMSS_create_passport_application_forms.rb`

### Step 7: Generate Case and Business Process

```bash
yes | bin/rails generate strata:case Passport --staff-controller
```

This command automatically creates:

-   `app/models/passport_case.rb` (extends `Strata::Case`)
-   `app/business_processes/passport_business_process.rb`
-   `db/migrate/YYYYMMDDHHMMSS_create_passport_cases.rb`
-   `app/controllers/passports_controller.rb`
-   Views for passport cases
-   Routes for passport cases

**Important:** After generating the case, you need to add the association to `PassportCase`:

Edit `app/models/passport_case.rb`:

```ruby
class PassportCase < Strata::Case

  attribute :application_form_id, :uuid
  attribute :status, :integer
  attribute :business_process_current_step, :string
  attribute :facts, :jsonb

  belongs_to :application_form, class_name: 'PassportApplicationForm', foreign_key: 'application_form_id'
end
```

### Step 8: Generate Task Model

```bash
yes | bin/rails generate strata:task ApproveApplication
```

This creates:

-   `app/models/approve_application_task.rb`
-   `spec/models/approve_application_task_spec.rb`

### Step 9: Configure Business Process

Edit `app/business_processes/passport_business_process.rb`:

```ruby
class PassportBusinessProcess < Strata::BusinessProcess

  def self.case_class
    "PassportCase".constantize
  end

  # Define steps
  applicant_task('submit_application')
  staff_task('review_application', ApproveApplicationTask)

  # Start the process when application form is created
  start_on_application_form_created('submit_application')

  # Define transitions
  transition('submit_application', 'PassportApplicationFormSubmitted', 'review_application')
  transition('review_application', 'ApplicationAccepted', 'end')
  transition('review_application', 'ApplicationRejected', 'end')
end
```

**Key points:**

-   `applicant_task` - Step performed by the applicant
-   `staff_task` - Step performed by staff, requires a task class
-   `start_on_application_form_created` - Automatically creates a case when form is created
-   `transition` - Defines how the process moves between steps based on events

### Step 10: Add Accept/Reject Methods to Task

Edit `app/models/approve_application_task.rb`:

```ruby
class ApproveApplicationTask < Strata::Task
  def accept!
    update!(status: :completed)
    Strata::EventManager.publish('ApplicationAccepted', {
      task_id: id,
      case_id: case_id
    })
  end

  def reject!
    update!(status: :completed)
    Strata::EventManager.publish('ApplicationRejected', {
      task_id: id,
      case_id: case_id
    })
  end
end
```

### Step 11: Create Application Form Controller

Create `app/controllers/passport_application_forms_controller.rb`:

```ruby
class PassportApplicationFormsController < ApplicationController
  before_action :authenticate_user!
  before_action :set_passport_application_form, only: [:show, :edit, :update, :submit]
  skip_after_action :verify_authorized
  skip_after_action :verify_policy_scoped

  def new
    @passport_application_form = PassportApplicationForm.new(user_id: current_user.id)
  end

  def create
    @passport_application_form = PassportApplicationForm.new(passport_application_form_params)
    @passport_application_form.user_id = current_user.id

    if @passport_application_form.save
      redirect_to @passport_application_form, notice: 'Application form created successfully.'
    else
      render :new, status: :unprocessable_entity
    end
  end

  def show
  end

  def edit
  end

  def update
    if @passport_application_form.update(passport_application_form_params)
      redirect_to @passport_application_form, notice: 'Application form updated successfully.'
    else
      render :edit, status: :unprocessable_entity
    end
  end

  def submit
    if @passport_application_form.submit_application
      redirect_to @passport_application_form, notice: 'Application submitted successfully.'
    else
      redirect_to @passport_application_form, alert: 'Unable to submit application.'
    end
  end

  private

  def set_passport_application_form
    @passport_application_form = PassportApplicationForm.find(params[:id])
  end

  def passport_application_form_params
    params.require(:passport_application_form).permit(:user_id, :status, :submitted_at)
  end
end
```

### Step 12: Create Application Form Views

Note : it should contain those fields which were used in the application form generator

Create `app/views/passport_application_forms/new.html.erb`:

```erb
<% content_for :title, "New Passport Application" %>

<h1 class="font-heading-2xl">
  New Passport Application
</h1>

<%= us_form_with model: @passport_application_form, url: passport_application_forms_path, local: true do |f| %>
  <%= f.hidden_field :user_id %>

  <p class="usa-intro">
    Fill out the form below to create your passport application.
  </p>

  <%= f.submit "Create Application", class: "usa-button" %>
<% end %>

<p>
  <%= link_to "Back", root_path, class: "usa-link" %>
</p>
```

Create `app/views/passport_application_forms/show.html.erb`:

```erb
<% content_for :title, "Passport Application" %>

<h1 class="font-heading-2xl">
  Passport Application
</h1>

<div class="bg-white padding-top-3 padding-bottom-5 padding-x-5 border border-base-lighter margin-top-3">
  <p>
    <strong>Status:</strong> <%= @passport_application_form.status || "Draft" %>
  </p>

  <% if @passport_application_form.submitted_at.present? %>
    <p>
      <strong>Submitted:</strong> <%= @passport_application_form.submitted_at.strftime("%B %d, %Y at %I:%M %p") %>
    </p>
  <% end %>

  <% unless @passport_application_form.submitted_at.present? %>
    <div class="margin-top-4">
      <%= button_to "Submit Application", submit_passport_application_form_path(@passport_application_form),
          method: :post,
          class: "usa-button usa-button--primary",
          data: { confirm: "Are you sure you want to submit this application? You won't be able to edit it after submission." } %>

      <%= link_to "Edit", edit_passport_application_form_path(@passport_application_form), class: "usa-button usa-button--outline margin-left-2" %>
    </div>
  <% else %>
    <p class="margin-top-4">
      <strong>This application has been submitted.</strong>
    </p>
  <% end %>
</div>

<p class="margin-top-3">
  <%= link_to "Back", root_path, class: "usa-link" %>
</p>
```

Create `app/views/passport_application_forms/edit.html.erb`:

```erb
<% content_for :title, "Edit Passport Application" %>

<h1 class="font-heading-2xl">
  Edit Passport Application
</h1>

<%= us_form_with model: @passport_application_form, url: passport_application_form_path(@passport_application_form), local: true do |f| %>
  <%= f.hidden_field :user_id %>

  <p class="usa-intro">
    Update your passport application information.
  </p>

  <%= f.submit "Update Application", class: "usa-button" %>
<% end %>

<p class="margin-top-3">
  <%= link_to "Back", @passport_application_form, class: "usa-link" %>
</p>
```

### Step 13: Update Staff Controllers

Edit `app/controllers/staff_controller.rb`:

```ruby
def case_classes
  [PassportCase]
end
```

Edit `app/controllers/tasks_controller.rb`:

```ruby
class TasksController < Strata::TasksController
  def index
    # Call parent to set up any default variables (@task_types, @unassigned_tasks, etc.)
    super

    # Ensure we're showing all tasks (pending and others)
    # Use TaskPolicy::Scope directly since Pundit can't find Strata::TaskPolicy
    @tasks = TaskPolicy::Scope.new(current_user, Strata::Task.all).resolve.order(created_at: :desc)

    # Set task_types if not already set by parent
    @task_types ||= Strata::Task.distinct.pluck(:type).compact

    # Set unassigned_tasks if not already set
    @unassigned_tasks ||= TaskPolicy::Scope.new(current_user, Strata::Task.where(assignee_id: nil).where(status: 'pending')).resolve
  end

  def show
    super
    @task = Strata::Task.find(params[:id])
    if @task.case_id.present? && @task.case_type.present?
      @case = @task.case_type.constantize.find(@task.case_id)
      @application_form = @case.application_form if @case.respond_to?(:application_form)
    end
    @assignee = User.find(@task.assignee_id) if @task.assignee_id.present?
  end

  def accept
    @task = Strata::Task.find(params[:id])
    authorize @task, :accept?

    if @task.is_a?(ApproveApplicationTask)
      @task.accept!
      redirect_to task_path(@task), notice: 'Application accepted successfully.'
    else
      redirect_to task_path(@task), alert: 'This action is not available for this task.'
    end
  end

  def reject
    @task = Strata::Task.find(params[:id])
    authorize @task, :reject?

    if @task.is_a?(ApproveApplicationTask)
      @task.reject!
      redirect_to task_path(@task), notice: 'Application rejected.'
    else
      redirect_to task_path(@task), alert: 'This action is not available for this task.'
    end
  end
end
```

Update `app/controllers/passports_controller.rb`:

```ruby
class PassportsController < StaffController
  # ... existing code ...

  def index
    @passports = PassportCase.all
  end

  def tasks
    @tasks = Array(@passport.tasks)
  end

  private

  def set_passport
    @passport = PassportCase.find(params[:id])
  end
end
```

### Step 14: Create Authorization Policies

Create `app/policies/task_policy.rb`:

```ruby
class TaskPolicy < ApplicationPolicy
  def index?
    user.present?
  end

  def show?
    user.present?
  end

  def update?
    user.present?
  end

  def accept?
    user.present? && record.status == 'pending'
  end

  def reject?
    user.present? && record.status == 'pending'
  end

  class Scope < Scope
    def resolve
      scope.all
    end
  end
end
```

Create `app/policies/approve_application_task_policy.rb`:

```ruby
class ApproveApplicationTaskPolicy < TaskPolicy
  # Inherits all methods from TaskPolicy
  # This is required because Pundit looks for policy matching the exact class name
end
```

Create `app/policies/passport_application_form_policy.rb`:

```ruby
class PassportApplicationFormPolicy < ApplicationPolicy
  def show?
    user.present? && (record.user_id == user.id || user_staff?)
  end

  def edit?
    user.present? && record.user_id == user.id && record.status != 'submitted'
  end

  def update?
    user.present? && record.user_id == user.id && record.status != 'submitted'
  end

  def create?
    user.present?
  end

  def new?
    user.present?
  end

  def submit?
    user.present? && record.user_id == user.id && record.status != 'submitted'
  end

  class Scope < Scope
    def resolve
      if user_staff?
        scope.all
      else
        scope.where(user_id: user.id)
      end
    end
  end

  private

  def user_staff?
    # You can implement staff check based on your user model
    false
  end
end
```

### Step 15: Create Task Views

Create `app/views/tasks/_approve_application_task_actions.html.erb`:

```erb
<% if @task.is_a?(ApproveApplicationTask) && @task.status == 'pending' %>
  <div class="actions margin-top-4">
    <%= button_to "Accept Application", accept_task_path(@task),
        method: :post,
        class: "usa-button usa-button--primary",
        data: { confirm: "Are you sure you want to accept this application?" } %>
    <%= button_to "Reject Application", reject_task_path(@task),
        method: :post,
        class: "usa-button usa-button--secondary margin-left-2",
        data: { confirm: "Are you sure you want to reject this application?" } %>
  </div>
<% end %>
```

Create `app/views/tasks/details/_approve_application_task.html.erb`:

```erb
<% if defined?(application_form) && application_form.present? %>
  <div class="bg-white padding-top-3 padding-bottom-5 padding-x-5 border border-base-lighter margin-top-3">
    <h2 class="font-heading-lg">Application Form Details</h2>

    <div class="margin-top-2">
      <p>
        <strong>Status:</strong> <%= application_form.status || "Draft" %>
      </p>

      <% if application_form.submitted_at.present? %>
        <p>
          <strong>Submitted:</strong> <%= application_form.submitted_at.strftime("%B %d, %Y at %I:%M %p") %>
        </p>
      <% end %>

      <% if application_form.user_id.present? %>
        <p>
          <strong>User ID:</strong> <%= application_form.user_id %>
        </p>
      <% end %>
    </div>
  </div>
<% end %>

<% if defined?(kase) && kase.present? %>
  <div class="bg-white padding-top-3 padding-bottom-5 padding-x-5 border border-base-lighter margin-top-3">
    <h2 class="font-heading-lg">Case Information</h2>

    <div class="margin-top-2">
      <p>
        <strong>Case ID:</strong> <%= kase.id %>
      </p>

      <% if kase.business_process_current_step.present? %>
        <p>
          <strong>Current Step:</strong> <%= kase.business_process_current_step %>
        </p>
      <% end %>

      <% if kase.status.present? %>
        <p>
          <strong>Case Status:</strong> <%= kase.status %>
        </p>
      <% end %>
    </div>
  </div>
<% end %>
```

Update `app/views/tasks/show.html.erb`:

```erb
<%= render template: 'strata/tasks/show', locals: {
  task: @task,
  assigned_user_display_text: @assignee&.full_name || "N/A",
  application_form: @application_form,
  kase: @case
} %>

<%= render partial: 'tasks/approve_application_task_actions' %>
```

### Step 16: Add Routes

Edit `config/routes.rb`:

```ruby
# Inside localized block
resources :passport_application_forms, only: [:new, :create, :show, :edit, :update] do
  member do
    post :submit
  end
end

# In staff scope
resources :tasks, only: [ :index, :show, :update ] do
  member do
    post :accept
    post :reject
  end
  collection do
    post :pick_up_next_task
  end
end
```

### Step 17: Configure Application

Edit `config/application.rb`:

```ruby
config.after_initialize do
  PassportBusinessProcess.start_listening_for_events
end
```

### Step 18: Database Migration

Run migrations:

```bash
bin/rails db:migrate
```

**Important:** you must implement the above 18 steps which are important steps to achieve our goal.

## Complete File Structure

**Important:** The `strata_tasks` table needs a `case_type` column for polymorphic associations. verify it in the
strata_tasks migration file, create a migration:

## Complete File Structure

### Models:

-   `app/models/passport_case.rb`
-   `app/models/passport_application_form.rb`
-   `app/models/approve_application_task.rb`

### Controllers:

-   `app/controllers/passport_application_forms_controller.rb`
-   `app/controllers/tasks_controller.rb` (modified)
-   `app/controllers/staff_controller.rb` (modified)
-   `app/controllers/passports_controller.rb` (modified)

### Business Process:

-   `app/business_processes/passport_business_process.rb`

### Policies:

-   `app/policies/task_policy.rb`
-   `app/policies/approve_application_task_policy.rb`
-   `app/policies/passport_application_form_policy.rb`

### Views:

-   `app/views/passport_application_forms/new.html.erb`
-   `app/views/passport_application_forms/show.html.erb`
-   `app/views/passport_application_forms/edit.html.erb`
-   `app/views/tasks/_approve_application_task_actions.html.erb`
-   `app/views/tasks/details/_approve_application_task.html.erb`
-   `app/views/tasks/show.html.erb` (modified)

### Migrations:

-   `db/migrate/YYYYMMDDHHMMSS_create_passport_cases.rb`
-   `db/migrate/YYYYMMDDHHMMSS_create_passport_application_forms.rb`
-   `db/migrate/YYYYMMDDHHMMSS_create_strata_tasks.rb`
-   `db/migrate/YYYYMMDDHHMMSS_add_case_type_to_strata_tasks.rb`

### Configuration:

-   `config/routes.rb` (modified)
-   `config/application.rb` (modified)

---

## How the Workflow Works

### For New Applications:

1. **User creates form:**

    - Navigate to `/passport_application_forms/new`
    - Create `PassportApplicationForm`
    - `PassportApplicationFormCreated` event is published
    - Business process listens → creates `PassportCase` with step `submit_application`

2. **User submits form:**

    - User clicks "Submit Application"
    - `submit_application` method is called (from `Strata::ApplicationForm`)
    - Form `submitted_at` is set
    - `PassportApplicationFormSubmitted` event is published
    - Business process transitions case to `review_application` step
    - `ApproveApplicationTask` is automatically created

3. **Staff reviews:**
    - Staff sees task at `/staff/tasks`
    - Staff clicks on task to view details
    - Staff clicks "Accept" or "Reject"
    - Task status changes to `completed`
    - Event (`ApplicationAccepted` or `ApplicationRejected`) is published
    - Business process transitions to `end` step
    - Case is closed

---

## Routes

### User-facing routes:

-   `GET /passport_application_forms/new` - Create new application
-   `POST /passport_application_forms` - Create application
-   `GET /passport_application_forms/:id` - View application
-   `GET /passport_application_forms/:id/edit` - Edit application
-   `PATCH /passport_application_forms/:id` - Update application
-   `POST /passport_application_forms/:id/submit` - Submit application

### Staff-facing routes:

-   `GET /staff` - Staff dashboard
-   `GET /staff/tasks` - All tasks
-   `GET /staff/tasks/:id` - Task detail
-   `POST /staff/tasks/:id/accept` - Accept application
-   `POST /staff/tasks/:id/reject` - Reject application
-   `GET /staff/passports` - All passport cases
-   `GET /staff/passports/:id` - Case detail

---

## Testing the Workflow

### Manual Testing Steps:

1. **Create a new application:**

    ```bash
    # Or use the UI: navigate to /passport_application_forms/new
    cd /Users/trimulabs/Documents/template-app-v2/nava-ai
    bin/rails runner "form = PassportApplicationForm.create!(user_id: User.first.id); puts 'Form created: ' + form.id.to_s"
    ```

2. **Verify case was created:**

    ```bash
    bin/rails runner "case_obj = PassportCase.last; puts 'Case: ' + case_obj.id.to_s + ', Step: ' + case_obj.business_process_current_step.to_s"
    ```

3. **Submit the form:**

    ```bash
    bin/rails runner "form = PassportApplicationForm.last; form.submit_application; puts 'Form submitted'"
    ```

4. **Verify task was created:**

    ```bash
    bin/rails runner "task = Strata::Task.last; puts 'Task: ' + task.id.to_s + ', Status: ' + task.status.to_s + ', Case: ' + task.case_id.to_s"
    ```

5. **Accept the task:**

    ```bash
    bin/rails runner "task = ApproveApplicationTask.where(status: 'pending').last; task.accept!; puts 'Task accepted'"
    ```

6. **Verify case is closed:**
    ```bash
    bin/rails runner "case_obj = PassportCase.last; puts 'Case step: ' + case_obj.business_process_current_step.to_s"
    ```

---

## Troubleshooting

### Tasks not appearing in dashboard:

-   Verify `strata_tasks` table exists (run migrations)
-   Check that `case_type` column exists in `strata_tasks` table
-   Verify business process transitions are correctly defined
-   Check that events are being published when forms are submitted
-   Verify `PassportBusinessProcess.start_listening_for_events` is called in `config/application.rb`
-   Check browser console for JavaScript errors
-   Clear browser cache and try incognito mode

### Tasks not being created:

-   Verify business process has `start_on_application_form_created` defined
-   Check that form was created after business process was listening
-   Verify events are being published (check Rails logs)
-   Ensure `case_type` column exists for polymorphic associations
-   Check that the case exists before form submission

### Forms without cases:

-   Forms created before the business process was set up won't have cases
-   These forms won't create tasks when submitted
-   Solution: Create new forms after business process is configured

### Authorization errors:

-   Ensure all required policies are created
-   Check that `TaskPolicy::Scope` is used correctly in TasksController
-   Verify user is authenticated and authorized

### Error: "undefined method 'application_form' for an instance of PassportCase":

-   **Cause:** The `PassportCase` model is missing the `belongs_to :application_form` association
-   **Solution:** Add the association to `app/models/passport_case.rb`:
    ```ruby
    belongs_to :application_form, class_name: 'PassportApplicationForm', foreign_key: 'application_form_id'
    ```
-   **Also verify:** The `TasksController#show` method properly handles polymorphic case lookup:
    ```ruby
    if @task.case_id.present? && @task.case_type.present?
      @case = @task.case_type.constantize.find(@task.case_id)
      @application_form = @case.application_form if @case.respond_to?(:application_form)
    end
    ```

---

## Key Concepts

### Event-Driven Architecture

-   Business processes listen for events
-   Events are published using `Strata::EventManager.publish`
-   Transitions happen automatically based on events

### Business Process Steps

-   `applicant_task` - Performed by the applicant (user)
-   `staff_task` - Performed by staff, automatically creates a task
-   `start_on_application_form_created` - Triggers case creation

### Automatic Task Creation

-   When transitioning to a `staff_task` step, a task is automatically created
-   The task class must be specified in the business process definition
-   Task is created with `pending` status and no assignee

### Event Payload Requirements

-   Events must include `case_id` or `application_form_id` to identify the case
-   The business process uses this to find the relevant case(s)

---

## Notes

-   The Strata SDK handles most of the event-driven workflow automatically
-   Business processes are event-driven and asynchronous
-   Cases and tasks are created automatically when events are published
-   Authorization is handled via Pundit policies
-   The workflow is extensible - you can add more steps and transitions as needed
-   Tasks are stored in the `strata_tasks` table with polymorphic case association
-   Cases are stored in type-specific tables (e.g., `passport_cases`)

---

## Next Steps

Potential enhancements:

1. Add more validation to the application form
2. Add email notifications when tasks are created
3. Add task assignment functionality
4. Add notes/comments to cases
5. Add document uploads to cases
6. Add more business process steps (e.g., verification, approval)
7. Add reporting/analytics for cases and tasks
