
<?php

  include 'Add_organization.php';
  // MySQL database credentials
  $servername = "localhost";
  $username = "root";
  $password = "your_db_password";
  $dbname = "ejood";

  // Create connection
  $conn = mysqli_connect($servername, $username, $password, $dbname);

  // Check connection
  if (!$conn) {
    die("Connection failed: " . mysqli_connect_error());
  }

  // Check if the form was submitted
  if ($_SERVER["REQUEST_METHOD"] == "POST") {
    // Retrieve form data
    $name = $_POST["organization_name"];
    $PHONE_NUMBER = $_POST["organization_phone"];
    $email = $_POST["Email"];
    $Region = $_POST["Address"];
    

    // SQL query to insert data into users table
    $stmt = mysqli_prepare($conn, "INSERT INTO organizations(organization_name, organization_phone, Email, organization_region) VALUES (?, ?, ?, ?)");
    mysqli_stmt_bind_param($stmt, "ssss", $name, $PHONE_NUMBER, $email, $Region);

    if (mysqli_stmt_execute($stmt)) {
      echo "User added successfully!";
    } else {
      echo "Error: " . htmlspecialchars(mysqli_stmt_error($stmt));
    }
  }

  // Close the database connection
  mysqli_close($conn);
?>



