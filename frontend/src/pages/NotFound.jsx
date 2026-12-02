import { Link } from "react-router-dom";
import PageTitle from "../components/PageTitle";

export default function NotFound() {
  return (
    <div>
      <PageTitle
        title="Page Not Found"
        subtitle="The page you requested does not exist."
      />
      <Link
        to="/"
        className="inline-flex items-center rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600"
      >
        Back to Home
      </Link>
    </div>
  );
}

