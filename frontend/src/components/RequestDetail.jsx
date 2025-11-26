import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { getRequest, approveRequest, rejectRequest, submitReceipt } from '../services/api'
import './RequestDetail.css'

function RequestDetail({ user, onLogout }) {
  const { id } = useParams()
  const navigate = useNavigate()
  const [request, setRequest] = useState(null)
  const [loading, setLoading] = useState(true)
  const [actionLoading, setActionLoading] = useState(false)
  const [showRejectModal, setShowRejectModal] = useState(false)
  const [showReceiptModal, setShowReceiptModal] = useState(false)
  const [rejectReason, setRejectReason] = useState('')
  const [comments, setComments] = useState('')
  const [receiptFile, setReceiptFile] = useState(null)
  const [message, setMessage] = useState('')

  useEffect(() => {
    loadRequest()
  }, [id])

  const loadRequest = async () => {
    try {
      setLoading(true)
      const data = await getRequest(id)
      setRequest(data)
    } catch (error) {
      console.error('Error loading request:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleApprove = async () => {
    if (!window.confirm('Are you sure you want to approve this request?')) {
      return
    }

    try {
      setActionLoading(true)
      await approveRequest(id, comments)
      setMessage('Request approved successfully!')
      loadRequest()
    } catch (error) {
      setMessage(error.response?.data?.error || 'Error approving request')
    } finally {
      setActionLoading(false)
    }
  }

  const handleReject = async () => {
    if (!rejectReason.trim()) {
      setMessage('Please provide a rejection reason')
      return
    }

    try {
      setActionLoading(true)
      await rejectRequest(id, rejectReason, comments)
      setMessage('Request rejected successfully!')
      setShowRejectModal(false)
      setRejectReason('')
      setComments('')
      loadRequest()
    } catch (error) {
      setMessage(error.response?.data?.error || 'Error rejecting request')
    } finally {
      setActionLoading(false)
    }
  }

  const handleReceiptSubmit = async () => {
    if (!receiptFile) {
      setMessage('Please select a receipt file')
      return
    }

    try {
      setActionLoading(true)
      const result = await submitReceipt(id, receiptFile)
      setMessage(result.message || 'Receipt submitted successfully!')
      if (result.validation) {
        setMessage(prev => prev + ` Validation: ${JSON.stringify(result.validation)}`)
      }
      setShowReceiptModal(false)
      setReceiptFile(null)
      loadRequest()
    } catch (error) {
      setMessage(error.response?.data?.error || 'Error submitting receipt')
    } finally {
      setActionLoading(false)
    }
  }

  const canApprove = () => {
    if (!request) return false
    if (user.role === 'approver_level_1' && !request.level_1_approved && request.status === 'pending') return true
    if (user.role === 'approver_level_2' && !request.level_2_approved && request.status === 'pending') return true
    return false
  }

  const canReject = () => {
    return request && request.status === 'pending' && (user.role === 'approver_level_1' || user.role === 'approver_level_2')
  }

  const canSubmitReceipt = () => {
    return request && request.status === 'approved' && user.role === 'staff'
  }

  if (loading) {
    return <div className="loading">Loading request details...</div>
  }

  if (!request) {
    return <div className="loading">Request not found</div>
  }

  return (
    <div>
      <nav className="navbar">
        <div className="navbar-content">
          <h1>Request Details</h1>
          <div className="navbar-actions">
            <button className="btn btn-secondary" onClick={() => navigate('/')}>
              Back to Dashboard
            </button>
            <button className="btn btn-secondary" onClick={onLogout}>
              Logout
            </button>
          </div>
        </div>
      </nav>

      <div className="container">
        <div className="card">
          <div className="request-header">
            <h2>{request.title}</h2>
            <span className={`badge ${request.status === 'pending' ? 'badge-pending' : request.status === 'approved' ? 'badge-approved' : 'badge-rejected'}`}>
              {request.status.toUpperCase()}
            </span>
          </div>

          <div className="request-details">
            <div className="detail-row">
              <strong>Description:</strong>
              <p>{request.description}</p>
            </div>
            <div className="detail-row">
              <strong>Amount:</strong>
              <p>${request.amount}</p>
            </div>
            <div className="detail-row">
              <strong>Created By:</strong>
              <p>{request.created_by?.username}</p>
            </div>
            <div className="detail-row">
              <strong>Created At:</strong>
              <p>{new Date(request.created_at).toLocaleString()}</p>
            </div>

            {request.level_1_approved && (
              <div className="detail-row">
                <strong>Level 1 Approved:</strong>
                <p>Yes - by {request.level_1_approved_by?.username} on {new Date(request.level_1_approved_at).toLocaleString()}</p>
              </div>
            )}

            {request.level_2_approved && (
              <div className="detail-row">
                <strong>Level 2 Approved:</strong>
                <p>Yes - by {request.level_2_approved_by?.username} on {new Date(request.level_2_approved_at).toLocaleString()}</p>
              </div>
            )}

            {request.rejection_reason && (
              <div className="detail-row">
                <strong>Rejection Reason:</strong>
                <p className="error">{request.rejection_reason}</p>
              </div>
            )}

            {request.items && request.items.length > 0 && (
              <div className="detail-row">
                <strong>Items:</strong>
                <ul>
                  {request.items.map((item, idx) => (
                    <li key={idx}>
                      {item.description} - Qty: {item.quantity} @ ${item.unit_price} = ${item.total_price}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {message && (
            <div className={message.includes('Error') ? 'error' : 'success'}>
              {message}
            </div>
          )}

          <div className="request-actions">
            {canApprove() && (
              <div className="action-group">
                <textarea
                  placeholder="Comments (optional)"
                  value={comments}
                  onChange={(e) => setComments(e.target.value)}
                  className="form-group textarea"
                />
                <button
                  className="btn btn-success"
                  onClick={handleApprove}
                  disabled={actionLoading}
                >
                  {actionLoading ? 'Processing...' : 'Approve'}
                </button>
              </div>
            )}

            {canReject() && (
              <button
                className="btn btn-danger"
                onClick={() => setShowRejectModal(true)}
                disabled={actionLoading}
              >
                Reject
              </button>
            )}

            {canSubmitReceipt() && (
              <button
                className="btn btn-primary"
                onClick={() => setShowReceiptModal(true)}
                disabled={actionLoading}
              >
                Submit Receipt
              </button>
            )}
          </div>

          {request.approval_history && request.approval_history.length > 0 && (
            <div className="approval-history">
              <h3>Approval History</h3>
              {request.approval_history.map((approval, idx) => (
                <div key={idx} className="approval-item">
                  <strong>{approval.approver?.username}</strong> - {approval.action} at Level {approval.approval_level}
                  {approval.comments && <p>{approval.comments}</p>}
                  <small>{new Date(approval.created_at).toLocaleString()}</small>
                </div>
              ))}
            </div>
          )}
        </div>

        {showRejectModal && (
          <div className="modal">
            <div className="modal-content">
              <h3>Reject Request</h3>
              <div className="form-group">
                <label>Rejection Reason *</label>
                <textarea
                  value={rejectReason}
                  onChange={(e) => setRejectReason(e.target.value)}
                  required
                />
              </div>
              <div className="form-group">
                <label>Comments</label>
                <textarea
                  value={comments}
                  onChange={(e) => setComments(e.target.value)}
                />
              </div>
              <div className="modal-actions">
                <button className="btn btn-danger" onClick={handleReject} disabled={actionLoading}>
                  Confirm Rejection
                </button>
                <button className="btn btn-secondary" onClick={() => setShowRejectModal(false)}>
                  Cancel
                </button>
              </div>
            </div>
          </div>
        )}

        {showReceiptModal && (
          <div className="modal">
            <div className="modal-content">
              <h3>Submit Receipt</h3>
              <div className="form-group">
                <label>Receipt File</label>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={(e) => setReceiptFile(e.target.files[0])}
                />
              </div>
              <div className="modal-actions">
                <button className="btn btn-primary" onClick={handleReceiptSubmit} disabled={actionLoading}>
                  Submit
                </button>
                <button className="btn btn-secondary" onClick={() => setShowReceiptModal(false)}>
                  Cancel
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default RequestDetail

