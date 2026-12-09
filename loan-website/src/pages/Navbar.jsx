
export const Navbar = () => {
  return (
    <nav className="navbar-container">

      {/* Logo */}
      <div className="navbar-contains">
        <div className="navbar-brand">
          <img className="icon" src="/logo.png" alt="Logo" />
          <span className="icon-text">LoanEase</span>
        </div>
      </div>

      {/* Navigation Links */}
      <div className="navbar-contains navbar-links">
        <div className="nav-link">Home</div>
        <div className="nav-link">Loans</div>
        <div className="nav-link">About</div>
        <div className="nav-link">Partner Banks</div>
        <div className="nav-link">FAQs</div>
        <div className="nav-link">Contact</div>
      </div>

      {/* Action Buttons */}
      <div className="navbar-contains navbar-actions">
        <button className="login-button">
          <svg
            className="login-icon"
            xmlns="http://www.w3.org/2000/svg"
            width="22"
            height="22"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <circle cx="12" cy="8" r="4" />
            <path d="M5 21v-2a7 7 0 0 1 14 0v2" />
          </svg>
          <span>Login</span>
        </button>

        <button className="apply-button">Apply Now</button>
      </div>

    </nav>
  );
};
