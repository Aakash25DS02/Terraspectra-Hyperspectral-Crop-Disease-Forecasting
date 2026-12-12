import { useEffect, useMemo, useState } from 'react'
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  Legend
} from 'recharts'
import './OperationsCenter.css'

const initialAlerts = [
  {
    id: 'ALT-001',
    zone: 'Zone C',
    crop: 'Maize',
    severity: 'Critical',
    score: 87,
    issue: 'High crop disease risk detected',
    description:
      'The demonstration risk score indicates a high-risk condition. Field inspection is recommended.',
    date: '2026-12-09',
    status: 'Open'
  },
  {
    id: 'ALT-002',
    zone: 'Zone B',
    crop: 'Maize',
    severity: 'Moderate',
    score: 52,
    issue: 'Moderate vegetation stress',
    description:
      'Monitor this zone for changes in crop health and possible stress progression.',
    date: '2026-12-09',
    status: 'Open'
  },
  {
    id: 'ALT-003',
    zone: 'Zone A',
    crop: 'Maize',
    severity: 'Low',
    score: 18,
    issue: 'Routine crop monitoring',
    description:
      'The demonstration risk score is low. Continue routine monitoring.',
    date: '2026-12-08',
    status: 'Resolved'
  },
  {
    id: 'ALT-004',
    zone: 'Zone D',
    crop: 'Maize',
    severity: 'Low',
    score: 22,
    issue: 'Routine crop monitoring',
    description:
      'No immediate high-risk condition is indicated by the demonstration score.',
    date: '2026-12-08',
    status: 'Open'
  }
]

const initialTasks = [
  {
    id: 1,
    title: 'Inspect Zone C for visible disease symptoms',
    zone: 'Zone C',
    priority: 'High',
    completed: false
  },
  {
    id: 2,
    title: 'Monitor vegetation condition in Zone B',
    zone: 'Zone B',
    priority: 'Medium',
    completed: false
  },
  {
    id: 3,
    title: 'Record routine observations in Zone A',
    zone: 'Zone A',
    priority: 'Low',
    completed: true
  }
]

const initialActivities = [
  {
    id: 1,
    type: 'System',
    title: 'Farm Operations Center initialized',
    description: 'Demo alerts and farm tasks loaded.',
    time: new Date().toISOString()
  }
]

const loadStoredData = (key, fallback) => {
  try {
    const savedData = localStorage.getItem(key)
    return savedData ? JSON.parse(savedData) : fallback
  } catch (error) {
    console.error(`Unable to load ${key}:`, error)
    return fallback
  }
}

export default function OperationsCenter () {
  const [alerts, setAlerts] = useState(() =>
    loadStoredData('terraspectra_alerts', initialAlerts)
  )

  const [tasks, setTasks] = useState(() =>
    loadStoredData('terraspectra_tasks', initialTasks)
  )

  const [activities, setActivities] = useState(() =>
    loadStoredData('terraspectra_activities', initialActivities)
  )
  const [activityFilter, setActivityFilter] = useState('All')
  const [activitySearch, setActivitySearch] = useState('')
  const [selectedAlert, setSelectedAlert] = useState(initialAlerts[0])
  const [severityFilter, setSeverityFilter] = useState('All')
  const [statusFilter, setStatusFilter] = useState('All')
  const [search, setSearch] = useState('')
  const [newTask, setNewTask] = useState('')
  const [taskZone, setTaskZone] = useState('Zone C')
  const [taskPriority, setTaskPriority] = useState('Medium')

  useEffect(() => {
    localStorage.setItem('terraspectra_alerts', JSON.stringify(alerts))
  }, [alerts])

  useEffect(() => {
    localStorage.setItem('terraspectra_tasks', JSON.stringify(tasks))
  }, [tasks])

  useEffect(() => {
    localStorage.setItem('terraspectra_activities', JSON.stringify(activities))
  }, [activities])

  const filteredAlerts = useMemo(() => {
    return alerts.filter(alert => {
      const matchesSeverity =
        severityFilter === 'All' || alert.severity === severityFilter

      const matchesStatus =
        statusFilter === 'All' || alert.status === statusFilter

      const query = search.toLowerCase()
      const matchesSearch =
        alert.id.toLowerCase().includes(query) ||
        alert.zone.toLowerCase().includes(query) ||
        alert.issue.toLowerCase().includes(query)

      return matchesSeverity && matchesStatus && matchesSearch
    })
  }, [alerts, severityFilter, statusFilter, search])

  const openAlerts = alerts.filter(alert => alert.status === 'Open')
  const criticalAlerts = openAlerts.filter(
    alert => alert.severity === 'Critical'
  )
  const completedTasks = tasks.filter(task => task.completed).length

  const addActivity = (type, title, description) => {
    const activity = {
      id: Date.now() + Math.random(),
      type,
      title,
      description,
      time: new Date().toISOString()
    }

    setActivities(current => [activity, ...current])
  }

  const filteredActivities = activities.filter(activity => {
    const matchesType =
      activityFilter === 'All' || activity.type === activityFilter

    const query = activitySearch.toLowerCase()

    const matchesSearch =
      activity.title.toLowerCase().includes(query) ||
      activity.description.toLowerCase().includes(query)

    return matchesType && matchesSearch
  })

  const activityAnalytics = useMemo(() => {
    const alertActivities = activities.filter(
      activity => activity.type === 'Alert'
    )

    const taskActivities = activities.filter(
      activity => activity.type === 'Task'
    )

    const completedTaskActivities = taskActivities.filter(
      activity => activity.title === 'Farm task completed'
    ).length

    const reopenedTaskActivities = taskActivities.filter(
      activity => activity.title === 'Farm task reopened'
    ).length

    return {
      totalActivities: activities.length,
      alertActivities: alertActivities.length,
      taskActivities: taskActivities.length,
      completedTaskActivities,
      reopenedTaskActivities,
      pendingTasks: tasks.filter(task => !task.completed).length
    }
  }, [activities, tasks])

  const activityChartData = [
    { name: 'Alerts', value: activityAnalytics.alertActivities },
    { name: 'Tasks', value: activityAnalytics.taskActivities },
    {
      name: 'System',
      value: activities.filter(activity => activity.type === 'System').length
    }
  ]

  const updateAlertStatus = (id, status) => {
    setAlerts(current =>
      current.map(alert => (alert.id === id ? { ...alert, status } : alert))
    )

    setSelectedAlert(current =>
      current?.id === id ? { ...current, status } : current
    )

    addActivity(
      'Alert',
      status === 'Resolved' ? 'Alert resolved' : 'Alert reopened',
      `${id} for ${alerts.find(alert => alert.id === id)?.zone || 'farm zone'}`
    )
  }

  const addTask = event => {
    event.preventDefault()

    if (!newTask.trim()) return

    const task = {
      id: Date.now(),
      title: newTask.trim(),
      zone: taskZone,
      priority: taskPriority,
      completed: false
    }

    setTasks(current => [task, ...current])
    addActivity(
      'Task',
      'Farm task created',
      `${task.title} — ${task.zone}, ${task.priority} priority`
    )
    setNewTask('')
  }

  const toggleTask = id => {
    const taskToUpdate = tasks.find(task => task.id === id)

    if (taskToUpdate) {
      addActivity(
        'Task',
        taskToUpdate.completed ? 'Farm task reopened' : 'Farm task completed',
        `${taskToUpdate.title} — ${taskToUpdate.zone}`
      )
    }

    setTasks(current =>
      current.map(task =>
        task.id === id ? { ...task, completed: !task.completed } : task
      )
    )
  }

  const exportAlerts = () => {
    const headers = [
      'Alert ID',
      'Zone',
      'Crop',
      'Severity',
      'Risk Score',
      'Issue',
      'Date',
      'Status'
    ]

    const rows = alerts.map(alert => [
      alert.id,
      alert.zone,
      alert.crop,
      alert.severity,
      alert.score,
      alert.issue,
      alert.date,
      alert.status
    ])

    const csv = [headers, ...rows]
      .map(row =>
        row.map(value => `"${String(value).replaceAll('"', '""')}"`).join(',')
      )
      .join('\n')

    const blob = new Blob([csv], {
      type: 'text/csv;charset=utf-8;'
    })

    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')

    link.href = url
    link.download = 'terraspectra-farm-alerts.csv'
    link.click()

    URL.revokeObjectURL(url)
  }

  return (
    <main className='page-content operations-page'>
      <div className='ops-header'>
        <div>
          <span className='ops-eyebrow'>FARM MANAGEMENT</span>
          <h1>Farm Operations Center</h1>
          <p>
            Monitor risk alerts, investigate farm zones and manage field
            activities from one workspace.
          </p>
        </div>

        <button className='ops-export-btn' onClick={exportAlerts}>
          ↓ Export Alerts
        </button>
      </div>

      <div className='ops-demo-notice'>
        <span>ⓘ</span>
        Demonstration data — these alerts are not live AI predictions.
      </div>

      <section className='ops-stat-grid'>
        <article className='ops-stat-card'>
          <div className='ops-stat-icon'>⚠</div>
          <span>Open Alerts</span>
          <strong>{openAlerts.length}</strong>
          <small>Require attention or monitoring</small>
        </article>

        <article className='ops-stat-card critical'>
          <div className='ops-stat-icon'>!</div>
          <span>Critical Alerts</span>
          <strong>{criticalAlerts.length}</strong>
          <small>Highest priority alerts</small>
        </article>

        <article className='ops-stat-card'>
          <div className='ops-stat-icon'>✓</div>
          <span>Resolved Alerts</span>
          <strong>
            {alerts.filter(alert => alert.status === 'Resolved').length}
          </strong>
          <small>Marked as resolved</small>
        </article>

        <article className='ops-stat-card'>
          <div className='ops-stat-icon'>☷</div>
          <span>Completed Tasks</span>
          <strong>
            {completedTasks}/{tasks.length}
          </strong>
          <small>Farm action checklist</small>
        </article>
      </section>

      <section className='ops-analytics-grid'>
        <article className='ops-analytics-card'>
          <span>Total Activities</span>
          <strong>{activityAnalytics.totalActivities}</strong>
          <small>Recorded activity events</small>
        </article>

        <article className='ops-analytics-card'>
          <span>Alert Activities</span>
          <strong>{activityAnalytics.alertActivities}</strong>
          <small>Resolved and reopened alerts</small>
        </article>

        <article className='ops-analytics-card'>
          <span>Task Activities</span>
          <strong>{activityAnalytics.taskActivities}</strong>
          <small>Created and updated tasks</small>
        </article>

        <article className='ops-analytics-card'>
          <span>Tasks Completed</span>
          <strong>{activityAnalytics.completedTaskActivities}</strong>
          <small>Task completion events</small>
        </article>

        <article className='ops-analytics-card'>
          <span>Tasks Reopened</span>
          <strong>{activityAnalytics.reopenedTaskActivities}</strong>
          <small>Previously completed tasks reopened</small>
        </article>

        <article className='ops-analytics-card'>
          <span>Pending Tasks</span>
          <strong>{activityAnalytics.pendingTasks}</strong>
          <small>Tasks awaiting completion</small>
        </article>
      </section>

      <section className='ops-section ops-chart-section'>
        <div className='ops-section-heading'>
          <div>
            <h2>Activity Distribution</h2>
            <p>Breakdown of recorded farm activities by category.</p>
          </div>
        </div>

        <div className='ops-activity-chart'>
          <ResponsiveContainer width='100%' height={300}>
            <PieChart>
              <Pie
                data={activityChartData}
                dataKey='value'
                nameKey='name'
                cx='50%'
                cy='50%'
                outerRadius={100}
                label
              >
                {activityChartData.map((entry, index) => (
                  <Cell
                    key={entry.name}
                    fill={['#3b82f6', '#10b981', '#8b5cf6'][index]}
                  />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className='ops-section'>
        <div className='ops-section-heading'>
          <div>
            <h2>Risk Alert Management</h2>
            <p>Search, filter and investigate farm-zone alerts.</p>
          </div>
          <span className='ops-count'>{filteredAlerts.length} alerts</span>
        </div>

        <div className='ops-filter-bar'>
          <input
            type='search'
            placeholder='Search alert, zone or issue...'
            value={search}
            onChange={event => setSearch(event.target.value)}
          />

          <select
            value={severityFilter}
            onChange={event => setSeverityFilter(event.target.value)}
          >
            <option value='All'>All severities</option>
            <option value='Critical'>Critical</option>
            <option value='Moderate'>Moderate</option>
            <option value='Low'>Low</option>
          </select>

          <select
            value={statusFilter}
            onChange={event => setStatusFilter(event.target.value)}
          >
            <option value='All'>All statuses</option>
            <option value='Open'>Open</option>
            <option value='Resolved'>Resolved</option>
          </select>
        </div>

        <div className='ops-alert-layout'>
          <div className='ops-alert-list'>
            {filteredAlerts.length === 0 ? (
              <div className='ops-empty'>
                <span>✓</span>
                <h3>No matching alerts</h3>
                <p>Try changing your search or filters.</p>
              </div>
            ) : (
              filteredAlerts.map(alert => (
                <button
                  key={alert.id}
                  className={`ops-alert-item ${
                    selectedAlert?.id === alert.id ? 'selected' : ''
                  }`}
                  onClick={() => setSelectedAlert(alert)}
                >
                  <div className='ops-alert-top'>
                    <span
                      className={`ops-severity ${alert.severity.toLowerCase()}`}
                    >
                      {alert.severity}
                    </span>
                    <span className='ops-alert-id'>{alert.id}</span>
                  </div>

                  <h3>{alert.issue}</h3>

                  <div className='ops-alert-meta'>
                    <span>{alert.zone}</span>
                    <span>Risk score: {alert.score}</span>
                  </div>

                  <div className='ops-alert-bottom'>
                    <span
                      className={`ops-status ${alert.status.toLowerCase()}`}
                    >
                      {alert.status}
                    </span>
                    <span>{alert.date}</span>
                  </div>
                </button>
              ))
            )}
          </div>

          <div className='ops-investigation'>
            {selectedAlert ? (
              <>
                <div className='ops-investigation-header'>
                  <div>
                    <span className='ops-eyebrow'>ALERT INVESTIGATION</span>
                    <h2>{selectedAlert.id}</h2>
                  </div>
                  <span
                    className={`ops-severity ${selectedAlert.severity.toLowerCase()}`}
                  >
                    {selectedAlert.severity}
                  </span>
                </div>

                <h3>{selectedAlert.issue}</h3>
                <p className='ops-description'>{selectedAlert.description}</p>

                <div className='ops-detail-grid'>
                  <div>
                    <span>Farm zone</span>
                    <strong>{selectedAlert.zone}</strong>
                  </div>
                  <div>
                    <span>Crop</span>
                    <strong>{selectedAlert.crop}</strong>
                  </div>
                  <div>
                    <span>Risk score</span>
                    <strong>{selectedAlert.score}/100</strong>
                  </div>
                  <div>
                    <span>Alert date</span>
                    <strong>{selectedAlert.date}</strong>
                  </div>
                </div>

                <div className='ops-risk-meter'>
                  <div>
                    <span>Risk score indicator</span>
                    <strong>{selectedAlert.score}%</strong>
                  </div>
                  <div className='ops-meter-track'>
                    <div
                      className={`ops-meter-fill ${selectedAlert.severity.toLowerCase()}`}
                      style={{ width: `${selectedAlert.score}%` }}
                    />
                  </div>
                </div>

                <div className='ops-investigation-note'>
                  <strong>Recommended field action</strong>
                  <p>
                    {selectedAlert.severity === 'Critical'
                      ? 'Prioritize field inspection and record visible symptoms.'
                      : selectedAlert.severity === 'Moderate'
                      ? 'Schedule a follow-up inspection and monitor crop condition.'
                      : 'Continue routine field observations.'}
                  </p>
                </div>

                {selectedAlert.status === 'Open' ? (
                  <button
                    className='ops-resolve-btn'
                    onClick={() =>
                      updateAlertStatus(selectedAlert.id, 'Resolved')
                    }
                  >
                    ✓ Mark as Resolved
                  </button>
                ) : (
                  <button
                    className='ops-reopen-btn'
                    onClick={() => updateAlertStatus(selectedAlert.id, 'Open')}
                  >
                    ↻ Reopen Alert
                  </button>
                )}
              </>
            ) : (
              <p>Select an alert to investigate.</p>
            )}
          </div>
        </div>
      </section>

      <section className='ops-section ops-task-section'>
        <div className='ops-section-heading'>
          <div>
            <h2>Farm Action Management</h2>
            <p>Create field activities and track their completion.</p>
          </div>
          <span className='ops-count'>
            {completedTasks} of {tasks.length} completed
          </span>
        </div>

        <form className='ops-task-form' onSubmit={addTask}>
          <input
            type='text'
            placeholder='Enter a new field activity...'
            value={newTask}
            onChange={event => setNewTask(event.target.value)}
          />

          <select
            value={taskZone}
            onChange={event => setTaskZone(event.target.value)}
          >
            <option>Zone A</option>
            <option>Zone B</option>
            <option>Zone C</option>
            <option>Zone D</option>
          </select>

          <select
            value={taskPriority}
            onChange={event => setTaskPriority(event.target.value)}
          >
            <option>High</option>
            <option>Medium</option>
            <option>Low</option>
          </select>

          <button type='submit'>+ Add Task</button>
        </form>

        <div className='ops-task-list'>
          {tasks.map(task => (
            <label
              key={task.id}
              className={`ops-task-item ${task.completed ? 'completed' : ''}`}
            >
              <input
                type='checkbox'
                checked={task.completed}
                onChange={() => toggleTask(task.id)}
              />

              <span className='ops-task-title'>{task.title}</span>
              <span className='ops-task-zone'>{task.zone}</span>
              <span className={`ops-priority ${task.priority.toLowerCase()}`}>
                {task.priority}
              </span>
              <span className='ops-task-status'>
                {task.completed ? 'Completed' : 'Pending'}
              </span>
            </label>
          ))}
        </div>
      </section>
      <section className='ops-section ops-activity-section'>
        <div className='ops-section-header'>
          <div>
            <h2>Farm Activity Timeline</h2>
            <p>Local demo history of alerts and farm task updates.</p>
          </div>
          <span className='ops-count'>
            {filteredActivities.length} activities
          </span>
        </div>

        <div className='ops-activity-controls'>
          <input
            type='text'
            placeholder='Search activity...'
            value={activitySearch}
            onChange={event => setActivitySearch(event.target.value)}
          />

          <select
            value={activityFilter}
            onChange={event => setActivityFilter(event.target.value)}
          >
            <option value='All'>All activities</option>
            <option value='System'>System</option>
            <option value='Alert'>Alerts</option>
            <option value='Task'>Tasks</option>
          </select>
        </div>

        <div className='ops-activity-list'>
          {filteredActivities.length > 0 ? (
            filteredActivities.map(activity => (
              <article className='ops-activity-item' key={activity.id}>
                <span
                  className={`ops-activity-dot ${activity.type.toLowerCase()}`}
                />

                <div className='ops-activity-content'>
                  <div className='ops-activity-meta'>
                    <span>{activity.type}</span>
                    <time>{new Date(activity.time).toLocaleString()}</time>
                  </div>
                  <h3>{activity.title}</h3>
                  <p>{activity.description}</p>
                </div>
              </article>
            ))
          ) : (
            <p className='ops-activity-empty'>No activities found.</p>
          )}
        </div>
      </section>
    </main>
  )
}
