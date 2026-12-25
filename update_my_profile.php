
<?php
session_start();
  if (!isset($_SESSION['user_id'])) {
    header('Location: login.html');
    exit;
  }
  include 'sighnup.html';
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

    $signup_firstname= $_POST["firstName"];
    $signup_lastname = $_POST["lastName"];
    $signup_phone = $_POST["phonenumber"];
    $signup_address = $_POST["Address"];
    $signup_email = $_POST["YourEmail"];
    $signup_username = $_POST["Username"];
    $signup_password = $_POST["Password"];
    $signup_Accounttype = $_POST["Accounttype"];




    $Uid= $_SESSION['user_id'];

    $stmt = mysqli_prepare($conn, "SELECT Uid FROM login WHERE Username = ? AND Uid <> ?");
    mysqli_stmt_bind_param($stmt, "si", $signup_username, $Uid);
    mysqli_stmt_execute($stmt);
    if ($signup_username === '' || mysqli_fetch_assoc(mysqli_stmt_get_result($stmt))) {
      die('<script>alert("This username is not available. Please choose another one."); window.location.href = "My_profile.php";</script>');
    }

    $stmt = mysqli_prepare($conn, "UPDATE login SET Fname=?, Lname=?, Account_type=?, email=?, phone=?, adress=?, Username=? WHERE Uid=?");
    mysqli_stmt_bind_param($stmt, "sssssssi", $signup_firstname, $signup_lastname, $signup_Accounttype, $signup_email, $signup_phone, $signup_address, $signup_username, $Uid);
    $updated = mysqli_stmt_execute($stmt);

    // A blank password field keeps the current password
    if ($updated && $signup_password !== '') {
      $password_hash = password_hash($signup_password, PASSWORD_DEFAULT);
      $stmt = mysqli_prepare($conn, "UPDATE login SET password=? WHERE Uid=?");
      mysqli_stmt_bind_param($stmt, "si", $password_hash, $Uid);
      $updated = mysqli_stmt_execute($stmt);
    }

    if ($updated) {
      echo '<script>alert("Your profile has been updated successfully!"); window.location.href = "My_profile.php";</script>';
    } else {
        echo "Error updating record: " . htmlspecialchars(mysqli_stmt_error($stmt));
    }
  
    mysqli_close($conn);
?>
