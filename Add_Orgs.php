<?php
  session_start();
  if (!isset($_SESSION['UserFullName'])) {
    header('Location: login.html');
    exit;
  }

  include 'Add_organization.html';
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
  //if ($_SERVER["REQUEST_METHOD"] == "POST") {
    // Retrieve form data
    $name = $_POST["organization_name"];
    $PHONE_NUMBER = $_POST["organization_phone"];
    $email = $_POST["Email"];
    $Region = $_POST["Address"];
    $Contact = $_POST["contact"];
    

    // SQL query to insert data into users table
    $stmt = mysqli_prepare($conn, "INSERT INTO organizations(organization_name, organization_phone, Email, organization_region,contact_person) VALUES (?, ?, ?, ?, ?)");
    mysqli_stmt_bind_param($stmt, "sssss", $name, $PHONE_NUMBER, $email, $Region, $Contact);

    if (mysqli_stmt_execute($stmt)) {
      echo '<script>alert("The organization has been added successfully!")</script>';
    } else {
      echo "Error: " . htmlspecialchars(mysqli_stmt_error($stmt));
    }
  //}

  // Close the database connection
  mysqli_close($conn);
?>




