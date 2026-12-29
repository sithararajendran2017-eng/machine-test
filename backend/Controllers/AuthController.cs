using System.Text.RegularExpressions;
using CandidateSearch.Api.Data;
using CandidateSearch.Api.Dtos;
using CandidateSearch.Api.Services;
using Microsoft.AspNetCore.Mvc;

namespace CandidateSearch.Api.Controllers;

[ApiController]
[Route("api/auth")]
public sealed class AuthController : ControllerBase
{
    private static readonly Regex StrongPasswordRegex =
        new(@"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^a-zA-Z\d]).{8,}$", RegexOptions.Compiled);

    private readonly CandidateRepository _repo;
    private readonly JwtTokenService _jwt;

    public AuthController(CandidateRepository repo, JwtTokenService jwt)
    {
        _repo = repo;
        _jwt = jwt;
    }

    [HttpPost("register")]
    public async Task<IActionResult> Register([FromBody] RegisterRequest request)
    {
        if (!StrongPasswordRegex.IsMatch(request.Password))
        {
            return BadRequest(new
            {
                message = "Validation failed.",
                errors = new
                {
                    password = new[]
                    {
                        "Password must be at least 8 characters and include uppercase, lowercase, digit, and special character."
                    }
                }
            });
        }

        var slug = string.IsNullOrWhiteSpace(request.TenantSlug) ? "acme" : request.TenantSlug.Trim().ToLowerInvariant();
        var tenantId = await _repo.GetTenantIdBySlugAsync(slug);
        if (tenantId is null)
        {
            return BadRequest(new { message = $"Unknown tenant '{slug}'." });
        }

        if (await _repo.EmailExistsAsync(tenantId.Value, request.Email.Trim()))
        {
            return Conflict(new { message = "Email is already registered for this tenant." });
        }

        var hash = BCrypt.Net.BCrypt.HashPassword(request.Password);
        var name = string.IsNullOrWhiteSpace(request.Name) ? request.Email.Split('@')[0] : request.Name.Trim();
        var age = request.Age is >= 18 and <= 100 ? request.Age.Value : (short)25;
        var gender = string.IsNullOrWhiteSpace(request.Gender) ? "Other" : request.Gender.Trim();
        var location = string.IsNullOrWhiteSpace(request.Location) ? "Kochi" : request.Location.Trim();
        var education = string.IsNullOrWhiteSpace(request.Education) ? "B.Tech" : request.Education.Trim();

        var id = await _repo.CreateCandidateAsync(
            tenantId.Value,
            request.Email.Trim(),
            hash,
            name,
            age,
            gender,
            location,
            education
        );

        return Created($"/api/candidates/{id}", new { id, email = request.Email.Trim(), tenant = slug });
    }

    [HttpPost("login")]
    public async Task<IActionResult> Login([FromBody] LoginRequest request)
    {
        var slug = string.IsNullOrWhiteSpace(request.TenantSlug) ? "acme" : request.TenantSlug.Trim().ToLowerInvariant();
        var tenantId = await _repo.GetTenantIdBySlugAsync(slug);
        if (tenantId is null)
        {
            return Unauthorized(new { message = "Invalid credentials." });
        }

        var candidate = await _repo.GetByEmailForLoginAsync(tenantId.Value, request.Email.Trim());
        if (candidate is null || !BCrypt.Net.BCrypt.Verify(request.Password, candidate.PasswordHash))
        {
            return Unauthorized(new { message = "Invalid credentials." });
        }

        await _repo.UpdateLastLoginAsync(tenantId.Value, candidate.Id);
        var (token, expiresIn) = _jwt.CreateToken(candidate.Id, tenantId.Value, candidate.Email);

        return Ok(new LoginResponse
        {
            Token = token,
            ExpiresIn = expiresIn,
        });
    }
}
