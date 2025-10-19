from flask import Flask, jsonify, request
import pandas as pd

# Initialize the Flask application
app = Flask(__name__)

# Load your data files
sprint_issues_file = 'data/sprint_issues_cleaned.csv'
sprint_backlog_file = 'data/sprint_backlog_with_effort.csv'

sprint_issues_df = pd.read_csv(sprint_issues_file)
sprint_backlog_df = pd.read_csv(sprint_backlog_file)

# Clean column names for consistency
sprint_issues_df.columns = sprint_issues_df.columns.str.strip().str.lower()
sprint_backlog_df.columns = sprint_backlog_df.columns.str.strip().str.lower()

# Calculate productivity for each ticket (worklog / estimated effort)
sprint_issues_df['productivity'] = sprint_issues_df['worklog'] / sprint_issues_df['estimated_effort']

# Endpoint 1: Get all projects
@app.route('/projects', methods=['GET'])
def get_projects():
    projects = sprint_issues_df['project'].dropna().unique()
    return jsonify({'projects': projects.tolist()})

# Endpoint 2: Get sprints for a selected project
@app.route('/sprints', methods=['GET'])
def get_sprints():
    project = request.args.get('project')
    sprints = sprint_issues_df[sprint_issues_df['project'] == project]['sprintid'].unique()
    return jsonify({'sprints': sprints.tolist()})

# Endpoint 3: Get employee productivity for a selected project and sprint
@app.route('/employee-productivity', methods=['GET'])
def get_employee_productivity():
    project = request.args.get('project')
    sprintid = int(request.args.get('sprintid'))
    
    # Filter the data for the selected project and sprint
    filtered_data = sprint_issues_df[(sprint_issues_df['project'] == project) & 
                                     (sprint_issues_df['sprintid'] == sprintid)]
    
    # Calculate employee productivity for the filtered sprint
    employee_productivity = filtered_data.groupby('creator')['productivity'].mean().reset_index()

    return jsonify(employee_productivity.to_dict(orient='records'))

# Endpoint 4: Get sprint-wise productivity for a selected project
@app.route('/sprint-productivity', methods=['GET'])
def get_sprint_productivity():
    project = request.args.get('project')

    # Filter data by project
    project_data = sprint_issues_df[sprint_issues_df['project'] == project]

    # Calculate sprint-wise productivity (average employee productivity per sprint)
    sprint_productivity = project_data.groupby('sprintid')['productivity'].mean().reset_index()

    return jsonify(sprint_productivity.to_dict(orient='records'))

# Endpoint 5: Get project-wise productivity (average sprint productivity)
@app.route('/project-productivity', methods=['GET'])
def get_project_productivity():
    # Calculate project-wise productivity (average of sprint-wise productivity)
    project_productivity = sprint_issues_df.groupby('project').apply(
        lambda x: x.groupby('sprintid')['productivity'].mean().mean()).reset_index(name='productivity')
    
    return jsonify(project_productivity.to_dict(orient='records'))


# Endpoint 6: Get Project Status
@app.route('/project-status', methods=['GET'])
def get_project_status():
    project = request.args.get('project')
    
    # Filter the dataset for the selected project (from sprint_issues_df)
    project_data = sprint_issues_df[sprint_issues_df['project'] == project]
    
    # Get the number of completed tickets (e.g., 'Completed' status)
    tickets_completed = project_data[project_data['status'].str.contains('Completed', case=False, na=False)].shape[0]

    # Backlog tickets are stored in sprint_backlog_df
    # Filter the backlog data for the selected project (from sprint_backlog_df)
    backlog_data = sprint_backlog_df[sprint_backlog_df['project'] == project]
    
    # Get the number of tickets in the backlog
    tickets_in_backlog = backlog_data.shape[0]

    # Total tickets = backlog tickets + completed tickets
    total_tickets = tickets_in_backlog + tickets_completed

    # Calculate the progress: (completed tickets / total tickets)
    progress = (tickets_completed / total_tickets) * 100 if total_tickets > 0 else 0
    
    # Find the current sprint ID by selecting the maximum sprint ID in the project (from sprint_issues_df)
    current_sprint_id = int(project_data['sprintid'].max())  # Convert to int

    # Backlog tickets are stored in sprint_backlog_df
    # Filter the backlog data for the selected project
    backlog_data = sprint_backlog_df[sprint_backlog_df['project'] == project]
    
    # Get the number of tickets in the backlog
    tickets_in_backlog = backlog_data.shape[0]

    # Prepare the response
    project_status = {
        'project': project,
        'total_tickets': total_tickets,
        'tickets_in_backlog': tickets_in_backlog,
        'tickets_completed': tickets_completed,
        'progress': f'{progress:.2f}%',  # Format as percentage
        'current_sprint_id': int(current_sprint_id)
    }

    # print(project_status)

    return jsonify(project_status)


# Endpoint 7: Get All Projects Status
@app.route('/all-project-status', methods=['GET'])
def get_all_projects_status():

    # Calculate productivity for each ticket (worklog / estimated effort)
    sprint_issues_df['productivity'] = sprint_issues_df['worklog'] / sprint_issues_df['estimated_effort']

    # Get the list of all unique projects
    projects = sprint_issues_df['project'].unique()
    
    # Initialize a list to store project statuses
    all_projects_status = []

    # Loop through each project to get its status
    for project in projects:
        # Filter the dataset for the selected project (for completed tickets)
        project_data = sprint_issues_df[sprint_issues_df['project'] == project]

        # Get the number of completed tickets (e.g., 'Completed' status)
        tickets_completed = project_data[project_data['status'].str.contains('Completed', case=False, na=False)].shape[0]

        # Backlog tickets are stored in sprint_backlog_df
        # Filter the backlog data for the selected project (for backlog tickets)
        backlog_data = sprint_backlog_df[sprint_backlog_df['project'] == project]

        # Get the number of tickets in the backlog
        tickets_in_backlog = backlog_data.shape[0]

        # Total tickets = backlog tickets + completed tickets
        total_tickets = tickets_in_backlog + tickets_completed

        # Calculate the progress: (completed tickets / total tickets)
        progress = (tickets_completed / total_tickets) * 100 if total_tickets > 0 else 0
        
        # Find the current sprint ID by selecting the maximum sprint ID in the project (from sprint_issues_df)
        current_sprint_id = int(project_data['sprintid'].max())  # Convert to int

        # Prepare the project status for this project
        project_status = {
            'project': project,
            'total_tickets': int(total_tickets),  # Total = backlog + completed tickets
            'tickets_in_backlog': int(tickets_in_backlog),  # Convert to int
            'tickets_completed': int(tickets_completed),  # Convert to int
            'progress': f'{progress:.2f}%',  # Format as percentage
            'current_sprint_id': current_sprint_id
        }

        # Append to the list of all project statuses
        all_projects_status.append(project_status)

    return jsonify(all_projects_status)

# Run the Flask application
if __name__ == '__main__':
    app.run(debug=True)
