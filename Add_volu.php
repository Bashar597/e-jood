<?php
  session_start();
  if (!isset($_SESSION['UserFullName'])) {
    header('Location: login.html');
    exit;
  }

  include 'Add_volunteer.html';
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
    $name = $_POST["Volunteer_name"];
    $phone_num = $_POST["Phone_number"];
    $Email = $_POST["Email"];
    $address = $_POST["address"];
    

    // SQL query to insert data into users table
    $stmt = mysqli_prepare($conn, "INSERT INTO volunteers(volunteer_name, volunteer_region, Email, volunteer_phone) VALUES (?, ?, ?, ?)");
    mysqli_stmt_bind_param($stmt, "ssss", $name, $address, $Email, $phone_num);

    if (mysqli_stmt_execute($stmt)) {
      echo '<script>alert("The volunteer has been added successfully!")</script>';
    } else {
      echo "Error: " . htmlspecialchars(mysqli_stmt_error($stmt));
    }
  //}

  // Close the database connection
  mysqli_close($conn);
?>



